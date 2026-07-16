"""
run_all_services.py
Starts all 6 RAG microservices in parallel using multiprocessing.

Usage:
    python run_all_services.py
"""

import multiprocessing
import os
import signal
import socket
import subprocess
import sys
import time

import uvicorn


SERVICES = [
    {"module": "document_service.main:app",  "port": 8001, "name": "Document Service"},
    {"module": "embedding_service.main:app",  "port": 8002, "name": "Embedding Service"},
    {"module": "retrieval_service.main:app",  "port": 8003, "name": "Retrieval Service"},
    {"module": "rerank_service.main:app",     "port": 8004, "name": "Rerank Service"},
    {"module": "llm_service.main:app",        "port": 8005, "name": "LLM Service"},
    {"module": "graph_service.main:app",      "port": 8006, "name": "Graph Service"},
]


def _port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _pids_on_port(port: int) -> list[int]:
    pids = set()
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True,
            text=True,
            check=False,
        )
        needle = f"127.0.0.1:{port}"
        for line in result.stdout.splitlines():
            if needle in line and "LISTENING" in line:
                parts = line.split()
                if parts:
                    try:
                        pids.add(int(parts[-1]))
                    except ValueError:
                        pass
    except Exception:
        pass
    return sorted(pids)


def free_ports(ports: list[int]):
    """Kill any leftover processes holding our service ports (Windows-safe)."""
    for port in ports:
        if not _port_in_use(port):
            continue
        pids = _pids_on_port(port)
        for pid in pids:
            if pid <= 0:
                continue
            print(f"[CLEANUP] Port {port} in use by PID {pid} — stopping it")
            try:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(pid), "/F", "/T"],
                        capture_output=True,
                        check=False,
                    )
                else:
                    os.kill(pid, signal.SIGTERM)
            except Exception as e:
                print(f"[WARN] Could not stop PID {pid}: {e}")
        # Brief wait for OS to release the socket
        for _ in range(20):
            if not _port_in_use(port):
                break
            time.sleep(0.25)


def run_service(module: str, port: int, name: str):
    """Run a single FastAPI service via uvicorn."""
    print(f"[START] {name} -> http://localhost:{port}")
    uvicorn.run(module, host="127.0.0.1", port=port, log_level="info")


def main():
    # Ensure imports resolve from project root
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    print("=" * 60)
    print("   AntiGravity RAG Platform - Starting All Services")
    print("=" * 60)

    ports = [svc["port"] for svc in SERVICES]
    free_ports(ports)

    processes = []

    for svc in SERVICES:
        p = multiprocessing.Process(
            target=run_service,
            args=(svc["module"], svc["port"], svc["name"]),
            daemon=True,
        )
        p.start()
        processes.append((svc["name"], p))
        time.sleep(0.5)

    # Wait briefly then verify listeners
    time.sleep(2)
    print()
    print("Service status:")
    all_ok = True
    for svc in SERVICES:
        ok = _port_in_use(svc["port"])
        status = "OK" if ok else "FAILED"
        if not ok:
            all_ok = False
        print(f"  [{status}] {svc['name']:25s} -> http://localhost:{svc['port']}/docs")
    print()
    if not all_ok:
        print("[WARN] Some services failed to bind. Check logs above.")
    print("Press Ctrl+C to stop all services.")
    print("=" * 60)

    try:
        for name, p in processes:
            p.join()
    except KeyboardInterrupt:
        print("\n[SHUTDOWN] Stopping all services...")
        for name, p in processes:
            p.terminate()
            p.join(timeout=3)
            print(f"  [X] {name} stopped")
        free_ports(ports)
        print("All services stopped.")
        sys.exit(0)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
