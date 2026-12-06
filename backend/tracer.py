"""Cloud Trace (OpenTelemetry) setup for VaaniRx latency tracing."""

import os

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "project-50446650-ad20-466e-aea")

_tracer = None


def _init_tracer():
    global _tracer
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter

        provider = TracerProvider()
        exporter = CloudTraceSpanExporter(project_id=PROJECT_ID)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
        _tracer = trace.get_tracer("vaanirx")
        print("[CloudTrace] Tracer initialized → Cloud Trace exporter active.", flush=True)
    except Exception as e:
        print(f"[CloudTrace] Init failed (no-op tracer): {e}", flush=True)
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.trace import TracerProvider
            provider = TracerProvider()
            trace.set_tracer_provider(provider)
            _tracer = trace.get_tracer("vaanirx")
        except Exception:
            _tracer = None


_init_tracer()


def get_tracer():
    return _tracer


class Span:
    """Thin context manager that wraps an OTel span (or is a no-op when tracing is unavailable)."""

    def __init__(self, name: str, attributes: dict = None):
        self._name = name
        self._attrs = attributes or {}
        self._span = None
        self._cm = None

    def __enter__(self):
        if _tracer:
            try:
                self._cm = _tracer.start_as_current_span(self._name)
                self._span = self._cm.__enter__()
                for k, v in self._attrs.items():
                    self._span.set_attribute(k, str(v))
            except Exception:
                pass
        return self

    def set_attribute(self, key: str, value):
        if self._span:
            try:
                self._span.set_attribute(key, str(value))
            except Exception:
                pass

    def __exit__(self, *args):
        if self._cm:
            try:
                self._cm.__exit__(*args)
            except Exception:
                pass
