import os
import subprocess
import sys
from getpass import getpass

from flask import Flask, jsonify, send_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(BASE_DIR, "northwind_pymysql.py")
REPORT = os.path.join(BASE_DIR, "northwind_report.html")


DB_PASS = os.getenv("DB_PASS", "")

app = Flask(__name__)


@app.route("/")
def index():
    return send_file(os.path.join(BASE_DIR, "index.html"))


@app.route("/generate", methods=["POST"])
def generate():
    
    env = {**os.environ, "DB_PASS": DB_PASS}
    result = subprocess.run(
        [sys.executable, SCRIPT],
        cwd=BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return jsonify(ok=False, error=result.stderr[-800:]), 500
    return jsonify(ok=True)


@app.route("/report")
def report():
   
    if not os.path.exists(REPORT):
        return "التقرير لسه ما اتعملش.", 404
    return send_file(REPORT)


if __name__ == "__main__":
    app.run(debug=False, port=5000)
