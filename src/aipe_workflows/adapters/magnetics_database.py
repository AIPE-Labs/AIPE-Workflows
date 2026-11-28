"""Deprecated module name, kept for workflow definitions written before 0.2.0.

The waveform-informed transformer design lives in AIPE-Magnetics-Design, not in
AIPE-Magnetics-Database; use ``aipe_workflows.adapters.magnetics_design``. This
alias is removed in 0.3.0.
"""

from .magnetics_design import WaveformInformedTransformerTask  # noqa: F401
