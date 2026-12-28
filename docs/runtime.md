# BNSH Runtime

The runtime is the stable application-facing layer between applications and model inference backends.

Current contract:
- chat(prompt)
- model_info() — optional metadata from an explicitly supplied legacy SDK backend; no metadata is fabricated for the mock.
- manager.ready — whether an inference provider is loaded.

Planned contracts:
- streaming
- structured output
- embeddings
- vision
- tool calls
- health() as a public facade method
- cancellation
- batching

Applications should depend on BNSHRuntime rather than a specific inference engine.

EchoBackend exists only to validate the contract and CI. It is not an AI model. An explicitly supplied SDK Backend instance takes precedence over development defaults. The default `auto` backend selects the mock only for `model="development"`; `backend="mock"` selects it explicitly. Any other model without a configured backend fails with RuntimeNotReady, and an unsupported backend name does not silently select the mock.
