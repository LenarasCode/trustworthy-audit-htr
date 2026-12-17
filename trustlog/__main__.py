"""Command line:
  python -m trustlog add-user <name> <clerk|reviewer|admin> <password>
  python -m trustlog process <image> [--fragment-id ID]     # runs WF-1 without the web panel
  python -m trustlog verify-audit
  python -m trustlog serve [--port 5000]
"""
import argparse
import json
from pathlib import Path

from . import audit
from .calibration import Calibrator
from .config import Config
from .db import Document, make_session_factory
from .pipeline import InlineJobRunner
from .recognizer import make_recognizer
from .rules import RuleEngine
from .storage import LocalObjectStore
from .web import create_app, create_user


def main(argv=None):
    p = argparse.ArgumentParser(prog="trustlog")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add-user"); a.add_argument("name"); a.add_argument("role"); a.add_argument("password")
    pr = sub.add_parser("process"); pr.add_argument("image"); pr.add_argument("--fragment-id")
    sub.add_parser("verify-audit")
    sv = sub.add_parser("serve"); sv.add_argument("--port", type=int, default=5000)
    sub.add_parser("worker")
    args = p.parse_args(argv)
    cfg = Config()

    if args.cmd == "add-user":
        create_user(cfg, args.name, args.role, args.password)
        print(f"user {args.name} ({args.role}) created")
    elif args.cmd == "process":
        data = Path(args.image).read_bytes()
        sf = make_session_factory(cfg.database_url)
        store = LocalObjectStore(cfg.storage_dir)
        with sf() as s, s.begin():
            doc = Document(filename=Path(args.image).name, sha256=store.put(data), uploaded_by="cli")
            s.add(doc); s.flush()
            audit.append(s, "cli", "document.uploaded", {"document_id": doc.id, "sha256": doc.sha256})
            doc_id = doc.id
        rec = make_recognizer(cfg.recognizer, cfg)
        runner = InlineJobRunner(sf, store, rec, RuleEngine(cfg.rules_file), cfg.confidence_threshold,
                                 Calibrator.load(cfg.calibration_file, rec.version))
        fid = args.fragment_id or Path(args.image).stem
        print(json.dumps(runner.submit(doc_id, store.put(data), "cli", fid), indent=2))
    elif args.cmd == "verify-audit":
        with make_session_factory(cfg.database_url)() as s:
            ok, bad = audit.verify_chain(s)
        print("audit chain intact" if ok else f"audit chain BROKEN at record {bad}")
        raise SystemExit(0 if ok else 1)
    elif args.cmd == "worker":
        from .jobs import configure
        configure(cfg).worker_main(["worker", "--loglevel=INFO", "--concurrency=1", "--pool=solo"])
    elif args.cmd == "serve":
        create_app(cfg).run(host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
