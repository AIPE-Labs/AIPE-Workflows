The three JSON Schemas of AIPE-PCB-Agent's interface for a design run (`automation/dab_v1/schema/` at its tag v0.4.1,
commit b20ae9e, MIT licence), copied unchanged. The tests of `aipe_workflows.adapters.pcb_boards` use
them to check that the board request the adapter writes and the summaries the stand-in `tests/fake_aipe_pcb.py`
returns have the agreed shape. Copy them again when the pinned release of AIPE-PCB-Agent changes.
