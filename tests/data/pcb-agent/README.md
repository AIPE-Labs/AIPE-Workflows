The three JSON Schemas of AIPE-PCB-Agent's interface for a design run (`automation/dab_v1/schema/` at commit 2b9efa4
of its 0.4.0 release branch, MIT licence), copied unchanged. The tests of `aipe_workflows.adapters.pcb_boards` use
them to check that the board request the adapter writes and the summaries the stand-in `tests/fake_aipe_pcb.py`
returns have the agreed shape. They are replaced by the schemas of the released v0.4.0 when the adapter is run
against the real tool.
