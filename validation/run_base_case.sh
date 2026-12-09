#!/usr/bin/env bash
# One visible Slurm job per base case: ./validation/run_base_case.sh 9 (or 118).
set -euo pipefail
export STEPS_PER_PERIOD="${STEPS_PER_PERIOD:-600}"
export EMT_SOLVER="${EMT_SOLVER:-structuralAD}"
export COMPILED_WARMUP="${COMPILED_WARMUP:-adaptive}"
export PROFILE_MODAL="${PROFILE_MODAL:-0}"
export DENSE_MODAL="${DENSE_MODAL:-0}"
export CONSISTENT_DAE_TANGENT="${CONSISTENT_DAE_TANGENT:-0}"
export TEMPORAL_GROWTH="${TEMPORAL_GROWTH:-0}"
export KRYLOV_DIM="${KRYLOV_DIM:-30}"
export CONTINGENCY_ID="${CONTINGENCY_ID:-}"
export MODE_COUNT="${MODE_COUNT:-12}"
[[ "$EMT_SOLVER" == structuralAD || "$EMT_SOLVER" == structuralCompiled ]] || {
    echo 'EMT_SOLVER must be structuralAD or structuralCompiled.' >&2; exit 2;
}
[[ "$COMPILED_WARMUP" == adaptive || "$COMPILED_WARMUP" == off || "$COMPILED_WARMUP" == full ]] || {
    echo 'COMPILED_WARMUP must be adaptive, off or full.' >&2; exit 2;
}
[[ "$STEPS_PER_PERIOD" =~ ^[1-9][0-9]*$ ]] && (( STEPS_PER_PERIOD >= 2 )) || {
    echo 'STEPS_PER_PERIOD must be an integer >= 2.' >&2; exit 2;
}
[[ "$KRYLOV_DIM" =~ ^[1-9][0-9]*$ ]] && (( KRYLOV_DIM >= 2 )) || {
    echo 'KRYLOV_DIM must be an integer >= 2.' >&2; exit 2;
}
[[ "$MODE_COUNT" =~ ^[1-9][0-9]*$ ]] || { echo 'MODE_COUNT must be positive.' >&2; exit 2; }
if [[ "${1:-}" == --worker ]]; then
    ROOT="$2"; CASE="$3"; RUN_DIR="$4"
else
    ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
    CASE="${1:-9}"
    [[ "$CASE" == 9 || "$CASE" == 118 ]] || { echo 'Usage: run_base_case.sh [9|118]' >&2; exit 2; }
    label=base
    if [[ -n "$CONTINGENCY_ID" ]]; then
        [[ "$CONTINGENCY_ID" =~ ^[1-9][0-9]*$ ]] || { echo 'CONTINGENCY_ID must be positive.' >&2; exit 2; }
        label="id${CONTINGENCY_ID}"
    fi
    RUN_DIR="$ROOT/outputs/validation/ieee${CASE}_${label}/$(date -u +%Y%m%dT%H%M%SZ)_$$"
    mkdir -p "$RUN_DIR"
    sbatch --account=bsc15 --qos=gp_debug --nodes=1 --ntasks=1 --cpus-per-task=8 \
        --time=02:00:00 --job-name="debug_${label}_${CASE}_${EMT_SOLVER}" --chdir="$ROOT" \
        --output="$RUN_DIR/slurm-%j.out" --error="$RUN_DIR/slurm-%j.err" \
        "$ROOT/validation/run_base_case.sh" --worker "$ROOT" "$CASE" "$RUN_DIR"
    echo "Results: $RUN_DIR"
    exit 0
fi
cd "$ROOT"
module load hdf5 python/3.12.1
unset PYTHONHOME PYTHONPATH
source "$ROOT/.venv/bin/activate"
export PYTHONPATH="$ROOT:$ROOT/VeraGrid_TenSyGrid/src"
export CONTINGENCIES_LOCAL=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
if [[ "$CASE" == 9 ]]; then
    GRID="$ROOT/VeraGrid_TenSyGrid/Grids_and_profiles/grids/IEEE 9 Bus.gridcal"
    DB="$ROOT/outputs/databases/results_IEEE_9_Bus.db"
else
    GRID="$ROOT/stability_analysis/stability_analysis/data/raw/IEEE118busNREL.raw"
    DB="$ROOT/outputs/databases/results_IEEE118busNREL.db"
fi
source_args=(--grid "$GRID")
if [[ -n "$CONTINGENCY_ID" ]]; then
    source_args=(--contingency-db "$DB" --contingency-id "$CONTINGENCY_ID")
fi
modal_args=()
if [[ "$PROFILE_MODAL" == 1 ]]; then
    modal_args+=(--profile-modal)
fi
if [[ "$DENSE_MODAL" == 1 ]]; then
    modal_args+=(--dense-modal)
fi
if [[ "$CONSISTENT_DAE_TANGENT" == 1 ]]; then
    modal_args+=(--consistent-dae-tangent)
fi
mode_count="$MODE_COUNT"
if [[ "$TEMPORAL_GROWTH" == 1 ]]; then
    modal_args+=(--temporal-growth)
    mode_count=1
fi
exec srun python -u -m validation.base_case "${source_args[@]}" --out "$RUN_DIR/results" \
    --steps "$STEPS_PER_PERIOD" --settle-periods 1 --modes "$mode_count" --balanced \
    --solver "$EMT_SOLVER" --compiled-warmup "$COMPILED_WARMUP" \
    --krylov-dim "$KRYLOV_DIM" "${modal_args[@]}"
