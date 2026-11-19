"""Show, under every notebook cell you run, which pipeline code (``kenya_rain``) it used.

In a notebook:

    from kenya_rain import notebook_trace
    notebook_trace.enable()            # entry points only; source hidden under a toggle
    notebook_trace.enable(deep=True)   # also the pipeline functions those functions call
    notebook_trace.disable()
    notebook_trace.show_source(read_table, verify.data_report)   # on demand

After each cell a collapsed "Pipeline interactions" panel lists the ``kenya_rain`` functions the
cell called (module, file:line, call count, first arguments) with their source code one click
away. The cell's own code is the cell itself, so notebook code and pipeline code stay linked.
Tracing uses ``sys.setprofile`` while a cell runs; use ``disable()`` if a heavy cell feels slow.
"""

from __future__ import annotations

import html
import inspect
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

PREFIX = "kenya_rain"
MAX_RECORDS = 60
_STATE: dict[str, Any] = {}


@dataclass
class Call:
    module: str
    name: str
    lineno: int
    depth: int
    args: str
    code: Any = field(repr=False, default=None)
    count: int = 1

    @property
    def where(self) -> str:
        return f"src/{self.module.replace('.', '/')}.py:{self.lineno}"

    @property
    def label(self) -> str:
        return f"{self.module}.{self.name}"


class Tracer:
    """Records calls into ``kenya_rain`` made while it is running."""

    def __init__(self, deep: bool = False, prefix: str = PREFIX):
        self.deep, self.prefix = deep, prefix
        self.calls: dict[tuple, Call] = {}
        self.active = False
        self._stack: list[Any] = []
        self._previous = None

    def start(self) -> None:
        self.calls, self._stack, self.active = {}, [], True
        self._previous = sys.getprofile()
        sys.setprofile(self._profile)

    def stop(self) -> list[Call]:
        if self.active:
            sys.setprofile(self._previous)
            self.active = False
        return list(self.calls.values())

    def _profile(self, frame, event, arg):
        if event == "call":
            module = frame.f_globals.get("__name__", "")
            if not module.startswith(self.prefix) or module == __name__:
                return   # not pipeline code (or this tracer itself, e.g. its own stop())
            if (not self._stack or self.deep) and not frame.f_code.co_name.startswith("<"):
                self._record(frame, module, depth=len(self._stack))
            self._stack.append(frame)
        elif event == "return" and self._stack and self._stack[-1] is frame:
            self._stack.pop()

    def _record(self, frame, module: str, depth: int) -> None:
        code = frame.f_code
        key = (module, code.co_name, code.co_firstlineno)
        if key in self.calls:
            self.calls[key].count += 1
        elif len(self.calls) < MAX_RECORDS:
            self.calls[key] = Call(module, code.co_name, code.co_firstlineno, depth,
                                   _format_args(frame), code)


def _format_args(frame, limit: int = 4, width: int = 60) -> str:
    try:
        info = inspect.getargvalues(frame)
        parts = []
        for name in info.args:
            if name in ("self", "cls"):
                continue
            text = repr(info.locals.get(name))
            parts.append(f"{name}={text if len(text) <= width else text[:width] + '...'}")
        if len(parts) > limit:
            parts = parts[:limit] + ["..."]
        return ", ".join(parts)
    except Exception:
        return ""


def _source(call: Call) -> str:
    try:
        return inspect.getsource(call.code)
    except (OSError, TypeError):
        return "(source not available)"


def render_html(calls: list[Call], with_source: bool = True) -> str:
    """HTML for the collapsed panel shown under a cell."""
    style = "font-family:monospace;font-size:12px;color:#5b7c99;margin:4px 0 8px 0;"
    if not calls:
        return f'<div style="{style}">Pipeline interactions: no kenya_rain functions called in this cell.</div>'
    rows = "".join(
        f"<tr><td style='padding:2px 10px 2px {8 + 14 * c.depth}px'><b>{html.escape(c.label)}</b></td>"
        f"<td style='padding:2px 10px'>{html.escape(c.where)}</td><td style='padding:2px 10px'>{c.count}x</td>"
        f"<td style='padding:2px 10px'>{html.escape(c.args)}</td></tr>"
        for c in calls)
    blocks = ""
    if with_source:
        blocks = "".join(
            f"<details style='margin:2px 0 2px 12px'><summary>source: {html.escape(c.label)}</summary>"
            f"<pre style='font-size:11px;overflow-x:auto'>{html.escape(_source(c))}</pre></details>"
            for c in calls)
    return (f'<details style="{style}"><summary>Pipeline interactions: {len(calls)} function(s) called '
            f"(click to expand)</summary><table style='font-size:12px;border-collapse:collapse'>"
            f"<tr><th align=left>function</th><th align=left>defined at</th><th align=left>calls</th>"
            f"<th align=left>first arguments</th></tr>{rows}</table>{blocks}</details>")


def render_text(calls: list[Call]) -> str:
    if not calls:
        return "Pipeline interactions: none"
    return "\n".join([f"Pipeline interactions ({len(calls)}):"] +
                     [f"  {'  ' * c.depth}{c.label}({c.args})  [{c.where}] x{c.count}" for c in calls])


def _get_ip():
    try:
        from IPython import get_ipython
        return get_ipython()
    except ImportError:
        return None


def _default_display(calls: list[Call], with_source: bool) -> None:
    try:
        from IPython.display import HTML, display
        display(HTML(render_html(calls, with_source)))
    except ImportError:
        print(render_text(calls))


def disable(ip=None) -> None:
    ip = ip or _get_ip()
    for event, fn in _STATE.pop("hooks", []):
        try:
            (ip or _STATE.get("ip")).events.unregister(event, fn)
        except Exception:
            pass


def enable(deep: bool = False, source: bool = True, ip=None,
           display_fn: Callable[[list[Call], bool], None] | None = None) -> bool:
    """Show a pipeline-interactions panel under every code cell that runs after this one.

    Returns False (and does nothing) outside IPython/Jupyter, so scripts can import notebooks' code.
    """
    ip = ip or _get_ip()
    if ip is None:
        print("notebook_trace: not running inside IPython/Jupyter; tracing is off.")
        return False
    disable(ip)
    tracer, show = Tracer(deep=deep), display_fn or _default_display

    def pre(*_a, **_k):
        tracer.start()

    def post(*_a, **_k):
        was_active = tracer.active
        calls = tracer.stop()
        if was_active:
            show(calls, source)

    ip.events.register("pre_run_cell", pre)
    ip.events.register("post_run_cell", post)
    _STATE.update(hooks=[("pre_run_cell", pre), ("post_run_cell", post)], ip=ip)
    return True


def show_source(*objects) -> None:
    """Display the source code of functions, classes or modules (e.g. ``show_source(read_table)``)."""
    for obj in objects:
        try:
            text = inspect.getsource(obj)
        except (OSError, TypeError):
            text = "(source not available)"
        name = getattr(obj, "__qualname__", getattr(obj, "__name__", repr(obj)))
        try:
            from IPython.display import HTML, display
            display(HTML(f"<details open><summary><b>{html.escape(name)}</b></summary>"
                         f"<pre style='font-size:12px;overflow-x:auto'>{html.escape(text)}</pre></details>"))
        except ImportError:
            print(f"--- {name} ---\n{text}")
