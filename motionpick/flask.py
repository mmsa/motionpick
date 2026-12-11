"""A single-field Flask form with optional correction timing diagnostics."""
from flask import Blueprint, jsonify, render_template, request

from .diagnostics import score_layers


def correction_form(validate, *, label="Display name", instructions="", name="motionpick_form"):
    """Create a blueprint. validate(value) returns an error message or None."""
    form = Blueprint(name, __name__, template_folder="templates")

    @form.get("/")
    def index():
        return render_template("motionpick/correction_form.html", label=label, instructions=instructions)

    @form.post("/")
    def submit():
        data = request.get_json()
        if not isinstance(data, dict) or not isinstance(data.get("name"), str):
            return jsonify(message="Enter a text value."), 400
        value = data["name"].strip()
        if not 1 <= len(value) <= 60:
            return jsonify(message="Enter 1 to 60 characters."), 422
        error = validate(value)
        if error:
            return jsonify(message=error), 422

        diagnostics = None
        if data.get("phases") is not None:
            try:
                diagnostics = score_layers({"task": "reaction-v1", "phases": data["phases"]})
            except ValueError:
                pass  # A malformed optional summary does not invalidate the form.
        return jsonify(message="Form accepted.", diagnostics=diagnostics)

    return form
