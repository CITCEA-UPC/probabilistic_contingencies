"""El càlcul només desconnecta els elements; no corregeix slack ni despatx."""
import ast
from collections import Counter
from itertools import chain
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import time
import unittest
from unittest.mock import Mock, patch


class Modes(list):
    @property
    def size(self): return len(self)
    @property
    def real(self): return [z.real for z in self]


class ContingencyPolicyTests(unittest.TestCase):
    def setUp(self):
        source=Path(__file__).resolve().parents[1]/'contingencies/contingency.py'
        tree=ast.parse(source.read_text())
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='calculate_contingency')
        self.grid=SimpleNamespace(
            lines=[SimpleNamespace(active=True,R=.1,X=.2) for _ in range(3)],
            generators=[SimpleNamespace(active=True,P=70+i*10,Vset=1.0) for i in range(2)],
            transformers2w=[SimpleNamespace(active=True,tap_module=1.0) for _ in range(2)],
            buses=[SimpleNamespace(name=f'bus {i}',is_slack=(i==0)) for i in range(3)])
        self.vge=Mock()
        self.vge.open_file.return_value=self.grid
        self.vge.power_flow.return_value=SimpleNamespace(converged=False)
        self.vge.power_flow3ph.return_value=SimpleNamespace(converged=True)
        self.scope={'time':time,'ast':ast,'json':json,'vge':self.vge,'STEPS_PER_PERIOD':600,
                    'np':SimpleNamespace(max=max),'STABLE_MAX_REAL_PART':1e-6,
                    'resolve_grid_path':lambda path:path,
                    'get_buses_with_few_connections':Mock(return_value=[]),
                    'get_islands_info':Mock(return_value=(1,[3])),
                    'attach_emt_models':Mock(),
                    'run_small_signal_emt_analysis':Mock(return_value={'emt_ok':True,'error':False}),
                    'run_small_signal_eigenvalues':Mock(return_value=Modes([-.1+1j])),
                    'EmtTopologyError':type('EmtTopologyError',(Exception,),{})}
        for name in ('OK','ISLANDING','ISOLATED_BUSES','PF_NOT_CONVERGED','PF3_ERROR','PF3_NOT_CONVERGED','EMT_TOPOLOGY_ERROR','SMALL_SIGNAL_ERROR'):
            self.scope['STATUS_'+name]=name.lower()
        exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),self.scope)
        self.definition={'grid_path':'test.raw','lines':'[1]','generators':'[0]','transformers':'[1]'}

    def calculate(self): return self.scope['calculate_contingency'](self.definition)

    def assert_network_preserved(self):
        self.assertEqual([l.active for l in self.grid.lines],[True,False,True])
        self.assertEqual([g.active for g in self.grid.generators],[False,True])
        self.assertEqual([t.active for t in self.grid.transformers2w],[True,False])
        self.assertEqual([g.P for g in self.grid.generators],[70,80])
        self.assertEqual([g.Vset for g in self.grid.generators],[1,1])
        self.assertEqual([b.is_slack for b in self.grid.buses],[True,False,False])
        self.assertEqual([t.tap_module for t in self.grid.transformers2w],[1,1])
        self.vge.OptimalPowerFlowDriver.assert_not_called()
        self.vge.PowerFlowDriver.assert_not_called()
        self.vge.PowerFlowDriver3Ph.assert_not_called()

    def test_failed_pf_is_classified_without_redispatch(self):
        result=self.calculate()
        self.assertEqual(result['status'],'pf_not_converged')
        self.assertFalse(result['opf_needed'])
        self.assertIsNone(result['opf_converged'])
        self.vge.power_flow3ph.assert_not_called()
        self.assert_network_preserved()

    def test_successful_case_preserves_original_slack_and_setpoints(self):
        self.vge.power_flow.return_value.converged=True
        result=self.calculate()
        self.assertEqual(result['status'],'ok')
        self.assertTrue(result['stable'])
        self.vge.power_flow3ph.assert_not_called()
        self.scope['run_small_signal_emt_analysis'].assert_called_once_with(
            self.grid,self.vge.power_flow.return_value,None)
        self.scope['run_small_signal_eigenvalues'].assert_called_once_with(
            self.grid,self.vge.power_flow.return_value,None)
        self.assert_network_preserved()

    def test_missing_sequence_data_is_not_fabricated_or_required(self):
        self.vge.power_flow.return_value.converged=True
        self.vge.power_flow3ph.side_effect=ValueError('missing Z0')
        for gen in self.grid.generators:
            gen.R0=gen.X0=gen.R2=gen.X2=1e-20
        result=self.calculate()
        self.assertEqual(result['status'],'ok')
        self.vge.power_flow3ph.assert_not_called()
        for gen in self.grid.generators:
            self.assertEqual((gen.R0,gen.X0,gen.R2,gen.X2),(1e-20,)*4)
        self.assert_network_preserved()

    def test_islanding_returns_risk_without_emt_or_modal_calculation(self):
        self.vge.power_flow.return_value.converged=True
        self.scope['get_islands_info'].return_value=(2,[1,2])
        result=self.calculate()
        self.assertEqual(result['status'],'islanding')
        self.assertEqual(result['n_islands'],2)
        self.assertIsNone(result['powerflow_converged'])
        self.assertTrue(result['islands'])
        self.assertFalse(result['stable'])
        self.assertFalse(result['errors'])
        self.scope['attach_emt_models'].assert_not_called()
        self.scope['run_small_signal_emt_analysis'].assert_not_called()
        self.scope['run_small_signal_eigenvalues'].assert_not_called()
        self.vge.power_flow.assert_not_called()
        self.assert_network_preserved()

    def test_connection_count_alone_does_not_reject_capacitive_terminal(self):
        self.vge.power_flow.return_value.converged=True
        self.scope['get_buses_with_few_connections'].return_value=[self.grid.buses[0]]
        result=self.calculate()
        self.assertEqual(result['status'],'ok')
        self.assertEqual(result['isolated_buses'],['bus 0'])
        self.scope['run_small_signal_emt_analysis'].assert_called_once()
        self.assert_network_preserved()

    def test_pilot_records_growth_and_does_not_claim_stability_from_one_mode(self):
        self.vge.power_flow.return_value.converged = True
        self.definition['pilot_dominant'] = True
        compute = Mock()
        module = SimpleNamespace(compute_dominant_mode=compute)
        with patch.dict(sys.modules, {'contingencies.dominant_mode': module}):
            for exponent, status in ((32.0, 'ok'), (-0.1, 'modal_dominant_unresolved')):
                with self.subTest(exponent=exponent):
                    compute.return_value = Modes([complex(exponent)]), {'relative_residual': 1e-10}
                    result = self.calculate()
                    self.assertEqual(result['status'], status)
                    self.assertFalse(result['stable'])
                    self.assertEqual(json.loads(result['eigenvalues']), [[exponent, 0.0]])
                    self.assertEqual(result['dominant_mode_performance']['relative_residual'], 1e-10)
            self.scope['get_islands_info'].return_value = (2, [1, 2])
            compute.reset_mock()
            self.assertEqual(self.calculate()['status'], 'islanding')
            compute.assert_not_called()
        self.scope['run_small_signal_emt_analysis'].assert_not_called()

    def test_native_topology_rejection_still_prevents_modes(self):
        self.vge.power_flow.return_value.converged=True
        self.scope['get_buses_with_few_connections'].return_value=[self.grid.buses[0]]
        self.scope['run_small_signal_emt_analysis'].side_effect=self.scope['EmtTopologyError']('floating')
        result=self.calculate()
        self.assertEqual(result['status'],'emt_topology_error')
        self.assertEqual(result['n_islands'],1)
        self.scope['run_small_signal_eigenvalues'].assert_not_called()
        self.assert_network_preserved()

    def test_unresolved_emt_does_not_run_modes(self):
        self.vge.power_flow.return_value.converged = True
        self.scope['run_small_signal_emt_analysis'].return_value = {'emt_ok': False, 'error': False}
        result = self.calculate()
        self.assertEqual(result['status'], 'emt_health_unresolved')
        self.assertTrue(result['powerflow_converged'])
        self.assertIsNone(result['eigenvalues'])
        self.scope['run_small_signal_eigenvalues'].assert_not_called()


class ModalDriverTests(unittest.TestCase):
    def setUp(self):
        source=Path(__file__).resolve().parents[1]/'contingencies/contingency.py'
        tree=ast.parse(source.read_text())
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_small_signal_eigenvalues')
        self.modes=[-.1+1j]
        self.driver=SimpleNamespace(logger=SimpleNamespace(entries=[]),
                                    results=SimpleNamespace(eigenvalues=self.modes),run=Mock())
        self.factory=Mock(return_value=self.driver)
        self.scope={'STEPS_PER_PERIOD':600,'SMALL_SIGNAL_MODES':12,
                    'EmtOptions':Mock(),'SmallSignalStabilityEmtOptions':Mock(),
                    'EmtSolverTypes':SimpleNamespace(StructuralAD='ad'),
                    'DynamicIntegrationMethod':SimpleNamespace(DaeTrapezoidal='trapezoidal'),
                    'EmtInitializationMethod':SimpleNamespace(Auto='auto'),
                    'SmallSignalEmtBuildTypes':SimpleNamespace(Arnoldi='arnoldi'),
                    'LogSeverity':SimpleNamespace(Error='error'),
                    'SmallSignalStabilityEmtDriver':self.factory}
        exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),self.scope)
        self.grid=SimpleNamespace(fBase=50)
        self.pf=object()
        self.pf3=object()

    def calculate(self):
        return self.scope['run_small_signal_eigenvalues'](self.grid,self.pf,self.pf3)

    def test_one_driver_receives_both_power_flows(self):
        self.assertIs(self.calculate(),self.modes)
        self.factory.assert_called_once()
        args=self.factory.call_args.kwargs
        self.assertIs(args['grid'],self.grid)
        self.assertIs(args['pf_results'],self.pf)
        self.assertIs(args['pf_results_3ph'],self.pf3)
        self.driver.run.assert_called_once_with()

    def test_construction_errors_prevent_modal_execution(self):
        self.driver.logger.entries=[SimpleNamespace(severity='error',message='invalid model')]
        with self.assertRaises(RuntimeError): self.calculate()
        self.driver.run.assert_not_called()

    def test_missing_modal_results_still_raise(self):
        self.driver.results=None
        with self.assertRaisesRegex(RuntimeError,'no results'): self.calculate()


class ConnectionCountTests(unittest.TestCase):
    def test_active_branches_and_injections_keep_the_same_terminal_rule(self):
        source=Path(__file__).resolve().parents[1]/'contingencies/contingency.py'
        tree=ast.parse(source.read_text())
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='get_buses_with_few_connections')
        scope={'Counter':Counter,'chain':chain}
        exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),scope)
        a,b,c,d=[object() for _ in range(4)]
        grid=SimpleNamespace(buses=[a,b,c,d],
            lines=[SimpleNamespace(active=True,bus_from=a,bus_to=b),
                   SimpleNamespace(active=True,bus_from=b,bus_to=c)],
            generators=[SimpleNamespace(active=True,bus=a)],
            loads=[],shunts=[SimpleNamespace(active=False,bus=c)],transformers2w=[])
        count=scope['get_buses_with_few_connections']
        self.assertEqual(count(grid),[c,d])
        grid.transformers2w.append(SimpleNamespace(active=True,bus_from=c,bus_to=d))
        grid.loads.append(SimpleNamespace(active=True,bus=d))
        self.assertEqual(count(grid),[])
        grid.lines[0].active=False
        self.assertEqual(count(grid),[a,b])


class ShuntParameterTests(unittest.TestCase):
    def test_zip_parameters_are_found_in_the_physical_child_block(self):
        source = Path(__file__).resolve().parents[1] / 'contingencies/contingency.py'
        tree = ast.parse(source.read_text())
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                        and node.name == '_set_model_parameter')
        scope = {'Any': object}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec'), scope)
        from collections import namedtuple
        variable = namedtuple('Variable', ['name'])
        child = SimpleNamespace(parameters={variable('omega'): None},
                                event_dict={variable('Q0_A_zip'): None})
        root = SimpleNamespace(name='zip', event_dict={}, parameters={}, set_parameter_in_model=Mock())
        root.get_all_blocks = lambda: [root, child]
        configure = scope['_set_model_parameter']
        configure(root, 'omega', 'zip', 377.0)
        configure(root, 'Q0_A', 'zip', 0.1)
        self.assertEqual([entry.kwargs for entry in root.set_parameter_in_model.call_args_list],
                         [{'var_name': 'omega', 'new_value': 377.0},
                          {'var_name': 'Q0_A_zip', 'new_value': 0.1}])


if __name__=='__main__': unittest.main()
