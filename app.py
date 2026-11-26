from flask import Flask, render_template

import typing_core as core

app = Flask(__name__)


@app.get("/")
def index():
    config = {"samples": core.SAMPLES, "ratings": core.RATINGS, "average": core.AVERAGE_WPM}
    return render_template("index.html", typing_config=config, durations=core.DURATIONS)


if __name__ == "__main__":
    app.run(debug=True)
