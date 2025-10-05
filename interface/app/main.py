from flask import Flask, render_template
import request

app = Flask(__name__)
SUPERVISOR_URL = "http://supervisor:8080"


@app.route("/")
def index():
    tasks = request.get(f"{SUPERVISOR_URL}/tasks").json()
    return render_template("index.html", tasks=tasks)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
