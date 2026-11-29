from pathlib import Path
import subprocess, time, shutil

root = Path(__file__).resolve().parent
out = root / "server" / "certs"
out.mkdir(parents=True, exist_ok=True)
raw = root / "app/src/main/res/raw"
raw.mkdir(parents=True, exist_ok=True)

def run(*args):
    subprocess.run(["openssl", *args], cwd=out, check=True)

def ca(name):
    run("req","-x509","-newkey","rsa:2048","-nodes","-keyout",name+".key",
        "-out",name+".pem","-days","90","-sha256","-subj","/CN="+name,
        "-addext","basicConstraints=critical,CA:TRUE",
        "-addext","keyUsage=critical,keyCertSign,cRLSign")

def leaf(name, issuer, host, days):
    run("req","-new","-newkey","rsa:2048","-nodes","-keyout",name+".key",
        "-out",name+".csr","-subj","/CN="+host)
    ext=out/(name+".ext")
    ext.write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:"+host+"\n")
    run("x509","-req","-in",name+".csr","-CA",issuer+".pem","-CAkey",issuer+".key",
        "-CAcreateserial","-out",name+".pem","-days",str(days),"-sha256","-extfile",ext.name)

ca("local-lab-ca")
ca("unknown-lab-ca")
leaf("valid","local-lab-ca","localhost",30)
leaf("unknown","unknown-lab-ca","localhost",30)
leaf("expired","local-lab-ca","localhost",0)
leaf("wrong-host","local-lab-ca","wrong.example.invalid",30)
shutil.copyfile(out/"local-lab-ca.pem",raw/"lab_ca.pem")
time.sleep(2)
run("verify","-CAfile","local-lab-ca.pem","-verify_hostname","localhost","valid.pem")
for name in ("unknown","expired","wrong-host"):
    p=subprocess.run(["openssl","verify","-CAfile","local-lab-ca.pem","-verify_hostname","localhost",name+".pem"],cwd=out)
    if p.returncode==0: raise RuntimeError(name+" unexpectedly verified")
# Export only ephemeral localhost leaf keys (never CA private keys) for the embedded loopback server.
for name in ("valid","unknown","expired","wrong-host"):
    filename = name.replace("-", "_") + "_leaf.p12"
    run("pkcs12","-export","-inkey",name+".key","-in",name+".pem",
        "-out",str(raw/filename),"-name","lab-leaf","-passout","pass:local-lab-only",
        "-keypbe","PBE-SHA1-3DES","-certpbe","PBE-SHA1-3DES","-macalg","sha1")
# Do not distribute CA signing keys or CSRs. Only local leaf keys are needed.
for p in out.iterdir():
    if p.name not in {n+ext for n in ("valid","unknown","expired","wrong-host") for ext in (".key",".pem")}:
        p.unlink()
