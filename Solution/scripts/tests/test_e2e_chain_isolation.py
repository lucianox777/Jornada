from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]


class ChainIsolation(unittest.TestCase):
    def test_residual_listener_rejected_and_owned_group_cleaned(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = """
source "$1/e2e-chain-isolation.sh"
chain_start "$2" "$2/log" python3 -c 'import socket,time,os,sys; from pathlib import Path; s=socket.socket(); s.bind(("127.0.0.1",0)); s.listen(); Path(sys.argv[1]).write_text(str(s.getsockname()[1])); os.fork(); time.sleep(60)' "$2/port"
owner=$chain_pid
trap 'chain_stop' EXIT
for i in {1..50}; do [[ -s "$2/port" ]] && break; sleep .05; done
port=$(cat "$2/port")
if chain_port_free "$port"; then exit 11; fi
if chain_listener "$$" "$port"; then exit 12; fi
chain_listener "$owner" "$port"
chain_stop
chain_port_free "$port"
"""
            subprocess.run(["bash", "-eu", "-c", script, "test", str(SCRIPTS), tmp],
                           check=True, timeout=15)
