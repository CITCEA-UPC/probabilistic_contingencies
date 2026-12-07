"""Valida el cas base sense modificar la xarxa ni la BD de contingències.

Aplicació PyCOMPSs per a proves petites a gp_debug. Executa el mateix model
amb passos temporals diferents, mesura el tancament del cicle i compara
Arnoldi amb l'espectre dens del mateix operador quan la dimensió ho permet.
La comparació d'operadors no és una validació física amb un motor independent.
"""
import argparse
import ast
import json
import math
import os
from pathlib import Path

try:
    if os.environ.get("CONTINGENCIES_LOCAL") == "1":
        raise ImportError("Serial validation requested")
    from pycompss.api.task import task
    from pycompss.api.api import compss_wait_on
    from pycompss.api.constraint import constraint
except ImportError:
    from contingencies.pycompss_dummies.task import task
    from contingencies.pycompss_dummies.api import compss_wait_on
    from contingencies.pycompss_dummies.constraint import constraint


def cycle_closure(trajectory, names, n_states):
    """Diferència entre extrems, escalada per variable; theta es compara mòdul 2π."""
    if len(trajectory) < 2 or not 0 < n_states <= len(names):
        raise ValueError('Invalid cycle dimensions')
    if any(len(row) != len(names) for row in trajectory):
        raise ValueError('Variable names do not match trajectory')
    if any(not math.isfinite(float(x)) for row in trajectory for x in row):
        raise ValueError('Non-finite trajectory')
    errors=[]
    for i,name in enumerate(names):
        delta=float(trajectory[-1][i]-trajectory[0][i])
        angle='theta' in name.lower()
        if angle: delta=math.remainder(delta,2*math.pi)
        scale=max(1.0,max(abs(float(row[i])) for row in trajectory))
        # Per angles, l'escala no ha de créixer amb el nombre de voltes acumulades.
        if angle: scale=1.0
        errors.append({'variable':name,'state':i<n_states,'angle_wrapped':angle,
                       'endpoint_difference':delta,'scaled_error':abs(delta)/scale})
    return {'max_state_error':max(e['scaled_error'] for e in errors[:n_states]),
            'max_all_variables_error':max(e['scaled_error'] for e in errors),
            'largest_errors':sorted(errors,key=lambda e:-e['scaled_error'])[:10],
            'wrapped_angles':[e['variable'] for e in errors if e['angle_wrapped']]}


@constraint(computing_units='1')
@task(returns=1)
def assess_base_case(grid_path, out_dir, steps_per_period, settle_periods, mode_count, balanced=False,
                     solver_type='structuralAD', compiled_warmup='adaptive', profile_modal=False,
                     krylov_dim=30, dense_modal=False, consistent_dae_tangent=False,
                     temporal_growth=False, contingency=None):
    import time
    import numpy as np
    import scipy.linalg as la
    from contingencies import contingency as ct
    from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_driver import SmallSignalStabilityEmtDriver, _capture_solver_jacobian
    from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_floquet_operator import EmtFloquetOperator
    from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
    from VeraGridEngine.Simulations.EMT.solvers.structural_compiled_solver import StructuralCompiledWarmupPolicy

    tic=time.perf_counter()
    target=Path(out_dir)/f'steps_{steps_per_period}_settle_{settle_periods}.json'
    if target.exists(): raise FileExistsError(target)
    grid=ct.vge.open_file(grid_path)
    outage = None
    n_islands = ct.get_islands_info(grid)[0] if contingency is None else None
    if contingency is not None:
        outage = {'id': contingency['contingency_id'], 'grid_path': contingency['grid_path']}
        for field, elements in (('lines', grid.lines), ('generators', grid.generators),
                                ('transformers', grid.transformers2w)):
            indices = ast.literal_eval(contingency[field])
            if any(type(index) is not int or not 0 <= index < len(elements) for index in indices):
                raise ValueError(f'Invalid indices for {field}: {indices}')
            for index in indices:
                elements[index].active = False
            outage[field] = indices
        n_islands = ct.get_islands_info(grid)[0]
        print(f'base_case: outage={outage}, islands={n_islands}', flush=True)
        if n_islands != 1:
            raise RuntimeError(f'Contingency does not leave a single island: {n_islands}')
    pf=ct.vge.power_flow(grid)
    pf3=None if balanced else ct.vge.power_flow3ph(grid)
    if not pf.converged or (pf3 is not None and not pf3.converged):
        raise RuntimeError('Base power flow did not converge')
    connection_count_candidates=[bus.name for bus in ct.get_buses_with_few_connections(grid)]
    # El recompte és diagnòstic. El constructor ORIGINAL de VeraGrid decideix
    # l'acceptació: un cop corregit el motor, no anticipem el rebuig amb la
    # mateixa heurística antiga. No es relaxa ni substitueix cap validació EMT.
    ct.attach_emt_models(grid)
    period=1/grid.fBase
    h=period/steps_per_period
    emt_options=ct.EmtOptions(time_step=h,simulation_time=settle_periods*period,
        tolerance=1e-6,solver_type=ct.EmtSolverTypes(solver_type),
        compiled_warmup_policy=StructuralCompiledWarmupPolicy(compiled_warmup),
        integration_method=ct.DynamicIntegrationMethod.DaeTrapezoidal,
        initialization_method=ct.EmtInitializationMethod.Auto,verbose=0)
    options=ct.SmallSignalStabilityEmtOptions(k=mode_count,target_period=period,
        ss_assessment_time=settle_periods*period,verbose=0,
        max_krylov_dim=krylov_dim,
        consistent_dae_tangent=consistent_dae_tangent,
        build_type=ct.SmallSignalEmtBuildTypes.Arnoldi)

    class MeasuredDriver(SmallSignalStabilityEmtDriver):
        def _build_consistent_tangent(self,*args,**kwargs):
            if consistent_dae_tangent:
                started = time.perf_counter()
                print('base_case: building consistent DAE tangent', flush=True)
            self.validation_tangent=super()._build_consistent_tangent(*args,**kwargs)
            if consistent_dae_tangent:
                tangent = self.validation_tangent
                if tangent is None:
                    raise RuntimeError('The requested consistent DAE tangent is missing')
                print(f'base_case: DAE tangent ready in {time.perf_counter() - started:.3f} s, '
                      f'basis shape={tangent.basis.shape}', flush=True)
            return self.validation_tangent

        def _capture_limit_cycle_and_evaluator(self,h,verbose=0):
            # Mateix solver i contracte de captura del motor; es comproven també
            # les banderes d'inicialització i convergència abans de calcular modes.
            print(f'base_case: capturing {self.sss_options.ss_assessment_time:g} s with h={h:g}',flush=True)
            build_start=time.perf_counter()
            solver=build_emt_solver(options=self.emt_options,problem=self.problem,t0=0,
                t_end=self.sss_options.ss_assessment_time,h=h,
                method=self.emt_options.integration_method,logger=self.logger)
            self.solver_build_s=time.perf_counter()-build_start
            print(f'base_case: solver built in {self.solver_build_s:.3f} s; starting integration',flush=True)
            simulate_start=time.perf_counter()
            t,y,d,initialized,converged=solver.simulate()
            if temporal_growth:
                self.capture_solver = solver
            self.simulate_s=time.perf_counter()-simulate_start
            self.temporal_health={'initialized':bool(initialized),'converged':bool(converged),
                                  'samples':len(t),'end_time':float(t[-1])}
            if not initialized or not converged: raise RuntimeError(f'Capture failed: {self.temporal_health}')
            print(f'base_case: capture completed, {len(t)} samples; calculating modes',flush=True)
            samples=round(self.sss_options.target_period/h)+1
            expected=math.ceil(self.sss_options.ss_assessment_time/h)+1
            if len(t)!=expected or len(t)<samples or not np.isfinite(y).all() or not np.isfinite(d).all():
                raise RuntimeError('Incomplete or nonfinite temporal capture')
            captured=(y[-samples:],d[-samples:],t[-samples:],
                      self.problem.get_floquet_jacobian_evaluator(_capture_solver_jacobian(
                          solver,self.emt_options.solver_type,self.emt_options.integration_method)),
                      np.array([c.value for c in self.problem.get_parameters_values()],dtype=float),
                      self.problem.get_variable_parameter_number())
            self.captured=captured
            return captured

    print(f'base_case: building EMT with {"balanced" if balanced else "balanced + three-phase"} PF seed',flush=True)
    driver=MeasuredDriver(grid=grid,emt_options=emt_options,sss_options=options,
                          pf_results=pf,pf_results_3ph=pf3)
    errors=[e for e in driver.logger.entries if e.severity==ct.LogSeverity.Error]
    if errors: raise RuntimeError('; '.join(map(str,errors)))
    print('base_case: constructor returned; starting modal workflow',flush=True)
    if profile_modal or dense_modal:
        run_with_modal_timings(driver, dense_modal=dense_modal)
    else:
        driver.run()
    if driver.results is None: raise RuntimeError('No modal results')
    result=driver.results
    if not result.eigenvalues.size or not np.isfinite(result.eigenvalues).all():
        raise RuntimeError('Missing or non-finite eigenvalues')
    y,d,t,jac,params,n_ev=driver.captured
    names=[var.name for var in driver.problem.state_and_algebraic_vars()]
    n_states=driver.problem.get_states_number()
    tangent=driver.validation_tangent
    operator=EmtFloquetOperator(problem=driver.problem,trajectory=y,h=h,n_states=n_states,
        method=emt_options.integration_method,jac_evaluator=jac,static_params=params,
        n_event_params=n_ev,t_trajectory=t,d_trajectory=d,
        initial_tangent_derivative=tangent.initial_derivative_map if tangent is not None else None)
    vectors=result.right_vecs
    if tangent is not None:
        from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_consistent_tangent import ProjectedEmtFloquetOperator
        operator=ProjectedEmtFloquetOperator(operator,tangent.basis)
        vectors=tangent.basis.T@vectors
    residuals=[]
    for mu,v in zip(result.multipliers,vectors.T):
        mv=operator.matvec(v.real)+1j*operator.matvec(v.imag)
        scale=np.linalg.norm(mv)+abs(mu)*np.linalg.norm(v)
        residuals.append(float(np.linalg.norm(mv-mu*v)/max(scale,1e-300)))
    report={'solver_type':solver_type,'compiled_warmup':compiled_warmup,'krylov_dim':krylov_dim,
        'modal_method':'dense' if dense_modal else 'arnoldi',
        'consistent_dae_tangent_requested':consistent_dae_tangent,
        'consistent_tangent_applied':tangent is not None,
        'solver_build_s':driver.solver_build_s,'simulate_s':driver.simulate_s,
        'steps_per_period':steps_per_period,'settle_periods':settle_periods,
        'target_period':period,'captured_period':float(t[-1]-t[0]),
        'powerflow_converged':bool(pf.converged),
        'pf3_converged':None if pf3 is None else bool(pf3.converged),
        'power_flow_seed':'balanced' if balanced else 'balanced_and_three_phase',
        'n_islands':n_islands,'contingency':outage,'temporal_health':driver.temporal_health,
        'connection_count_candidates':connection_count_candidates,
        'state_count':n_states,'operator_dimension':operator.shape[0],
        'cycle_closure':cycle_closure(y,names,n_states),
        'multipliers':[[float(z.real),float(z.imag)] for z in result.multipliers],
        'eigenvalues':[[float(z.real),float(z.imag)] for z in result.eigenvalues],
        'max_real_part':float(result.eigenvalues.real.max()),
        'relative_eigenpair_residuals':residuals,'max_relative_residual':max(residuals)}
    report['dense_check']={'skipped':True,'reason':'operator dimension exceeds 256'}
    if dense_modal:
        spectrum = driver.dense_spectrum
        report['dense_spectrum'] = [[float(z.real),float(z.imag)] for z in spectrum]
        report['dense_check'] = {'mode_count': len(spectrum),
                                 'max_real_part': float(np.log(np.abs(spectrum).max()) / period)}
    elif operator.shape[0]<=256:
        dense=np.column_stack([operator.matvec(e) for e in np.eye(operator.shape[0])])
        mu_dense=la.eigvals(dense)
        distances=[float(np.min(np.abs(mu_dense-mu))) for mu in result.multipliers]
        report['dense_check']={'mode_count':len(mu_dense),
            'max_real_part':float(np.log(np.abs(mu_dense).max())/period),
            'max_selected_multiplier_distance':max(distances),
            'multipliers':[[float(z.real),float(z.imag)] for z in mu_dense]}
    if temporal_growth:
        from validation.temporal_growth import assess_temporal_growth

        report['temporal_growth'] = assess_temporal_growth(
            driver.problem, driver.capture_solver, driver.captured, tangent,
            result.multipliers[0], result.right_vecs[:, 0], h, residuals[0],
        )
    out=Path(out_dir);out.mkdir(parents=True,exist_ok=True)
    stem=f'steps_{steps_per_period}_settle_{settle_periods}'
    np.savez_compressed(out/(stem+'.npz'),time=t,values=y,derivatives=d,names=np.array(names))
    report['execution_time']=time.perf_counter()-tic
    (out/(stem+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report



def dense_eigenpairs(operator):
    """Form the native linear operator's matrix and solve its full spectrum."""
    from time import perf_counter

    import numpy as np
    from scipy.linalg import eig

    size = operator.shape[0]
    matrix = np.empty((size, size), dtype=operator.dtype, order='F')
    basis = np.zeros(size, dtype=operator.dtype)
    started = last_log = perf_counter()
    print(f'modal profile: building dense monodromy matrix, size={size}', flush=True)
    for column in range(size):
        basis[column] = 1
        matrix[:, column] = operator.matvec(basis)
        basis[column] = 0
        now = perf_counter()
        if column == 0 or now - last_log >= 30:
            print(f'modal profile: dense columns={column + 1}/{size}, elapsed={now - started:.3f} s', flush=True)
            last_log = now
    print(f'modal profile: dense matrix ready in {perf_counter() - started:.3f} s, diagonalizing', flush=True)
    started = perf_counter()
    result = eig(matrix, overwrite_a=True)
    print(f'modal profile: dense eigensolve finished in {perf_counter() - started:.3f} s', flush=True)
    return result


def run_with_modal_timings(driver, dense_modal=False):
    """Log native Floquet and Arnoldi stages even if Slurm stops the run."""
    from time import perf_counter
    from unittest.mock import patch

    from VeraGridEngine.Simulations.SmallSignalStabilityEmt import (
        small_signal_stability_emt_driver as engine,
    )

    build_operator = engine.EmtFloquetOperator
    eigs = engine.spla.eigs

    def timed_operator(*args, **kwargs):
        print('modal profile: building Floquet operator', flush=True)
        started = perf_counter()
        operator = build_operator(*args, **kwargs)
        print(f'modal profile: Floquet operator ready in {perf_counter() - started:.3f} s', flush=True)
        return operator

    def timed_eigs(operator, *args, **kwargs):
        if dense_modal:
            # The native Arnoldi driver still selects the dominant modes and maps results.
            spectrum, vectors = dense_eigenpairs(operator)
            driver.dense_spectrum = spectrum
            return spectrum, vectors
        started = last_log = perf_counter()
        calls = 0
        matvec_seconds = 0.0
        print(f'modal profile: starting ARPACK, shape={operator.shape}, '
              f'k={kwargs.get("k")}, ncv={kwargs.get("ncv")}', flush=True)

        def timed_matvec(vector):
            nonlocal calls, last_log, matvec_seconds
            before = perf_counter()
            result = operator.matvec(vector)
            now = perf_counter()
            calls += 1
            matvec_seconds += now - before
            if calls == 1 or now - last_log >= 30:
                print(f'modal profile: ARPACK elapsed={now - started:.3f} s, '
                      f'matvecs={calls}, matvec time={matvec_seconds:.3f} s', flush=True)
                last_log = now
            return result

        measured = engine.spla.LinearOperator(operator.shape, matvec=timed_matvec, dtype=operator.dtype)
        try:
            return eigs(measured, *args, **kwargs)
        finally:
            print(f'modal profile: ARPACK exited after {perf_counter() - started:.3f} s, '
                  f'matvecs={calls}, matvec time={matvec_seconds:.3f} s', flush=True)

    with patch.object(engine, 'EmtFloquetOperator', timed_operator), patch.object(engine.spla, 'eigs', timed_eigs):
        driver.run()
    if dense_modal and not hasattr(driver, 'dense_spectrum'):
        # Small systems already take the native dense fallback.
        from scipy.linalg import eigvals

        if driver.last_monodromy_matrix is None:
            raise RuntimeError('No dense monodromy result')
        driver.dense_spectrum = eigvals(driver.last_monodromy_matrix)
    print('modal profile: native driver returned', flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--grid')
    source.add_argument('--contingency-db', help='Read one outage definition from this SQLite catalogue.')
    parser.add_argument('--contingency-id', type=int)
    parser.add_argument('--out',required=True)
    parser.add_argument('--steps',type=int,nargs='+',default=[600,1200])
    parser.add_argument('--settle-periods',type=int,default=1)
    parser.add_argument('--modes',type=int,default=12)
    parser.add_argument('--solver',choices=['structuralAD','structuralCompiled'],default='structuralAD')
    parser.add_argument('--compiled-warmup',choices=['adaptive','off','full'],default='adaptive')
    parser.add_argument('--profile-modal', action='store_true', help='Log Floquet setup and ARPACK progress (serial runs).')
    parser.add_argument('--dense-modal', action='store_true', help='Solve the full Floquet spectrum directly (serial runs).')
    parser.add_argument('--consistent-dae-tangent', action='store_true',
                        help='Use the native DAE-consistent tangent for the Floquet operator.')
    parser.add_argument('--temporal-growth', action='store_true',
                        help='Check dominant-mode growth with nonlinear EMT at two amplitudes.')
    parser.add_argument('--krylov-dim', type=int, default=30, help='Requested minimum size of the Arnoldi subspace.')
    parser.add_argument('--balanced',action='store_true',
                        help='Initialize from balanced PF only; do not run three-phase PF.')
    args=parser.parse_args()
    if bool(args.contingency_db) != (args.contingency_id is not None):
        parser.error('--contingency-db and --contingency-id must be supplied together')
    if (args.profile_modal or args.dense_modal) and os.environ.get('CONTINGENCIES_LOCAL') != '1':
        parser.error('--profile-modal and --dense-modal require CONTINGENCIES_LOCAL=1')
    if args.krylov_dim < 2:
        parser.error('--krylov-dim must be >= 2')
    if args.temporal_growth and (not args.consistent_dae_tangent or args.solver != 'structuralCompiled'
                                 or args.settle_periods != 1):
        parser.error('--temporal-growth requires a one-period StructuralCompiled run with a consistent DAE tangent')
    if min(args.steps)<2 or args.settle_periods<1 or args.modes<1:
        parser.error('steps >= 2, settle-periods >= 1 and modes >= 1 required')
    contingency = None
    if args.contingency_db:
        from contingencies.contingency import resolve_grid_path
        from contingencies.storage import load_definitions

        contingency, = load_definitions(args.contingency_db, [args.contingency_id])
        args.grid = resolve_grid_path(contingency['grid_path'])
    # Un sol cas físic, executat amb cada configuració numèrica per separat.
    for steps in args.steps:
        report=compss_wait_on(assess_base_case(str(Path(args.grid).resolve()),
            str(Path(args.out).resolve()),steps,args.settle_periods,args.modes,args.balanced,
            args.solver,args.compiled_warmup,args.profile_modal,args.krylov_dim,args.dense_modal,
            args.consistent_dae_tangent,args.temporal_growth,contingency))
        print(json.dumps({k:report[k] for k in ['steps_per_period','settle_periods',
            'max_real_part','max_relative_residual','cycle_closure','dense_check','execution_time']},indent=2),flush=True)


if __name__=='__main__': main()
