# Resultats generats

Aquesta carpeta conté dades locals d’execució i queda exclosa de Git, excepte aquest fitxer.

- `databases/`: bases de dades de contingències i resultats.
- `plots/risk_analysis/`: CSV, resum JSON i gràfics de risc per xarxa.
- `plots/modal_analysis/`: figures modals desades explícitament.
- `logs/compss/`: logs del llançador PyCOMPSs i directori `.COMPSs/`.
- `logs/slurm/`: logs dels jobs històrics de Slurm.
- `profiles/`: perfils i figures de rendiment existents.
- `reorganization.json`: registre local dels trasllats, amb SHA-256 de les BD traslladades.

El preprocess crea `databases/` si falta. Els llançadors i els analitzadors creen les seves carpetes de sortida quan les necessiten. No cal versionar els resultats per executar el pipeline.

## Informe del pipeline

Per defecte, els informes es desen a
`outputs/plots/risk_analysis/<nom-de-la-BD-sense-.db>/`.
Amb `--risk-out carpeta`, el pipeline usa la ruta indicada.

The reporting stage writes the English report to `risk_report.pdf` and
keeps its LaTeX source as `risk_report.tex`. Plots use `risk_*.svg`.
The same directory contains component results in `<grid>_risk_index.csv`,
case-level diagnoses in `<grid>_scenarios.csv`, and counts and coverage in
`<grid>_summary.json`. For `results_IEEE_9_Bus.db`, the default report directory
is `outputs/plots/risk_analysis/results_IEEE_9_Bus/`.

Els experiments aïllats solen passar `--risk-out` per agrupar la BD,
els logs i els informes a la seva carpeta de `validation/`. El cens
directe N−1/N−2 també hi desa els seus CSV per casos i elements.
