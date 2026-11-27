from app.agent.orchestrator import AtlasOrchestrator


def test_fast_local_routing_without_network(monkeypatch):
    orch = AtlasOrchestrator()
    # Ensure LLM is never called for local fast-path commands
    monkeypatch.setattr(orch.llm, "generate", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("LLM should not be called")))

    status = orch.handle_command("check system status", source="pytest")
    assert "CPU load is" in status

    files = orch.handle_command("list workspace", source="pytest")
    assert isinstance(files, str)
