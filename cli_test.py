import time
from app.agent.orchestrator import AtlasOrchestrator


def run_cli() -> None:
    orchestrator = AtlasOrchestrator()
    print("🤖 Atlas Core Online (Text Mode). Type 'exit' to quit.\n")

    while True:
        try:
            command = input("You > ").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if not command:
            continue
        if command.lower() in {"exit", "quit"}:
            print("🤖 Atlas > Going offline.")
            break

        t0 = time.perf_counter()
        try:
            reply = orchestrator.handle_command(command)
            elapsed = time.perf_counter() - t0
            print(f"🤖 Atlas ({elapsed:.2f}s) > {reply}\n")
        except Exception as exc:
            print(f"⚠️ Error: {exc}\n")


if __name__ == "__main__":
    run_cli()