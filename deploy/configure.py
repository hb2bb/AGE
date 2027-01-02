"""First-time Linux setup. Do not print credentials or include them in arguments."""
import argparse
from getpass import getpass
import os
from pathlib import Path
import re
import secrets

p=argparse.ArgumentParser()
p.add_argument("origin")
p.add_argument("--admin",default="operator")
p.add_argument("--provider",choices=["deepseek","openai"],default="deepseek")
p.add_argument("--godot",default="/usr/local/bin/godot")
args=p.parse_args()
if not re.fullmatch("https://[a-z0-9.-]+(:[0-9]{1,5})?",args.origin):
    p.error("Expected https://games.example.com without a trailing slash.")
if not re.fullmatch("[A-Za-z0-9_.-]{1,48}",args.admin):
    p.error("Invalid account name.")
if not re.fullmatch("/[a-zA-Z0-9_./-]+",args.godot) or not os.access(args.godot,os.X_OK):
    p.error("Set --godot to an installed executable.")
os.umask(0o077)
config=Path("/etc/age/server.env")
include=config.with_name("proxy-secret.conf")
if config.exists() or include.exists():
    p.error("Refusing to overwrite configuration. Edit the existing environment file instead.")
secret=secrets.token_hex(32)
lines=[f"AGE_ORIGIN={args.origin}",f"AGE_ADMIN={args.admin}",f"AGE_GODOT={args.godot}",
       f"AGE_PROVIDER={args.provider}",f"AGE_PROXY_SECRET={secret}"]
for service in ["OPENAI"]+(["DEEPSEEK"] if args.provider=="deepseek" else []):
    key=getpass(f"{service}_API_KEY: ").strip()
    if not re.fullmatch("sk-[a-zA-Z0-9_-]{12,250}",key):
        p.error("Invalid key format.")
    lines.append(f"{service}_API_KEY={key}")
with config.open("x") as f:
    f.write("\n".join(lines)+"\n")
with include.open("x") as f:
    f.write(f"proxy_set_header X-AGE-Proxy {secret};\n")
