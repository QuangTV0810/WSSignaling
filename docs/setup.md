# Setup and Run

This repository includes a default server configuration file at `.default.conf`.
The Python signaling server reads `.conf` by default.

## Create the active configuration

If `.conf` is missing, create it from the default template:

```bash
cp .default.conf .conf
```

## Python virtual environment

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Start the server

Run the helper script from the repository root:

```bash
./run_server.sh
```

The script will:
- create `.conf` from `.default.conf` if needed
- create and activate the `.venv` virtual environment
- install dependencies from `requirements.txt`
- start the server with `python3 main.py`
