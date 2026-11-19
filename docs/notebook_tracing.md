# Notebook tracing: seeing which pipeline code a cell ran

Notebooks only *call* the pipeline in `src/kenya_rain/`. To make that link visible, and to speed up
debugging, add two lines near the top of a notebook (after the imports):

```python
from kenya_rain import notebook_trace
notebook_trace.enable()
```

After every code cell you run from then on, a collapsed **Pipeline interactions** panel appears
under the output. It lists each `kenya_rain` function the cell called, with:

| Column | Meaning |
|---|---|
| function | module and name, e.g. `kenya_rain.data.clean.aggregate_daily` |
| defined at | `src/...py:line`, so you can jump straight to the code |
| calls | how many times the cell called it |
| first arguments | the arguments of the first call (long values are shortened) |

Expand **source: ...** under the table to read the exact code that ran.

## Options

```python
notebook_trace.enable(deep=True)          # also list the pipeline functions those functions call (call tree)
notebook_trace.enable(source=False)       # table only, no source blocks
notebook_trace.show_source(read_table)    # show any function's source on demand
notebook_trace.disable()                  # switch it off
```

## Using it to debug

1. Find the cell whose output looks wrong.
2. Open its panel: which pipeline function produced the value, and with which arguments?
3. Expand the source, or open the file at the shown line, and check the logic.
4. If the cause is deeper, rerun the cell with `enable(deep=True)` to see the full call chain.
5. Reproduce the problem in a unit test (`tests/`) once you understand it.

## Notes

- It uses `sys.setprofile` while a cell runs, so very heavy pandas cells can run a bit slower; use
  `disable()` for those.
- Outside Jupyter (a plain script) `enable()` prints a note and does nothing.
- Only `kenya_rain` code is listed; pandas and other libraries are ignored.
- Implementation: `src/kenya_rain/notebook_trace.py`; tests: `tests/test_notebook_trace.py`.
