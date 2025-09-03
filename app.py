from flask import Flask, render_template, request, send_file, jsonify, redirect, url_for
import csv, io, os
from werkzeug.utils import secure_filename
import PyPDF2

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
DESCRIPTOR_FOLDER = os.path.join(UPLOAD_FOLDER, 'descriptor')
os.makedirs(DESCRIPTOR_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['DESCRIPTOR_FOLDER'] = DESCRIPTOR_FOLDER

students = []
grading_descriptor_filename = None  # stores uploaded descriptor filename

def get_descriptor(total):
    if total == 0:
        return "Not Completed"
    elif 1 <= total <= 4:
        return "Yet to Meet Expectations"
    elif 5 <= total <= 8:
        return "In Line with Expectations"
    elif 9 <= total <= 12:
        return "Above Expectations"
    else:
        return "Exceptional"

@app.route("/", methods=["GET", "POST"])
def index():
    global grading_descriptor_filename
    if request.method == "POST":
        # Add student manually
        name = request.form.get("name")
        sen = "sen" in request.form
        research = int(request.form.get("research") or 0)
        understanding = int(request.form.get("understanding") or 0)
        evaluation = int(request.form.get("evaluation") or 0)
        presentation = int(request.form.get("presentation") or 0)
        comment = request.form.get("comment") or ""

        total = research + understanding + evaluation + presentation
        descriptor = get_descriptor(total)

        students.append({
            "name": name,
            "sen": sen,
            "research": research,
            "understanding": understanding,
            "evaluation": evaluation,
            "presentation": presentation,
            "total": total,
            "descriptor": descriptor,
            "comment": comment
        })

    return render_template("index.html", students=students, grading_descriptor=grading_descriptor_filename)

@app.route("/update/<int:student_id>", methods=["POST"])
def update(student_id):
    student = students[student_id]
    data = request.json
    student["name"] = data.get("name", student["name"])
    student["sen"] = data.get("sen", student["sen"])
    student["research"] = int(data.get("research", student["research"]))
    student["understanding"] = int(data.get("understanding", student["understanding"]))
    student["evaluation"] = int(data.get("evaluation", student["evaluation"]))
    student["presentation"] = int(data.get("presentation", student["presentation"]))
    student["comment"] = data.get("comment", student["comment"])
    student["total"] = student["research"] + student["understanding"] + student["evaluation"] + student["presentation"]
    student["descriptor"] = get_descriptor(student["total"])
    return jsonify(student)

@app.route("/delete/<int:student_id>", methods=["POST"])
def delete(student_id):
    if 0 <= student_id < len(students):
        students.pop(student_id)
        return jsonify({"status": "success"})
    return jsonify({"status": "error"}), 400

@app.route("/export")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "SEN", "Research", "Understanding", "Evaluation", "Presentation", "Total", "Descriptor", "Comment"])
    for s in students:
        writer.writerow([
            s["name"],
            "Yes" if s["sen"] else "No",
            s["research"],
            s["understanding"],
            s["evaluation"],
            s["presentation"],
            s["total"],
            s["descriptor"],
            s["comment"]
        ])
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode("utf-8")),
                     mimetype="text/csv",
                     as_attachment=True,
                     download_name="CBA_Grades.csv")

@app.route("/import_pdf", methods=["POST"])
def import_pdf():
    file = request.files.get("pdf_file")
    if not file:
        return "No file uploaded", 400
    filename = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filename)

    pdf_reader = PyPDF2.PdfReader(filename)
    text = ""
    for page in pdf_reader.pages:
        text += page.extract_text() + "\n"

    for line in text.splitlines():
        name = line.strip()
        if name:
            students.append({
                "name": name,
                "sen": False,
                "research": 0,
                "understanding": 0,
                "evaluation": 0,
                "presentation": 0,
                "total": 0,
                "descriptor": "Not Completed",
                "comment": ""
            })
    return redirect("/")

@app.route("/upload_descriptor", methods=["POST"])
def upload_descriptor():
    global grading_descriptor_filename
    file = request.files.get("descriptor_file")
    if not file:
        return redirect("/")
    filename = secure_filename(file.filename)
    path = os.path.join(app.config['DESCRIPTOR_FOLDER'], filename)
    file.save(path)
    grading_descriptor_filename = filename
    return redirect("/")

@app.route("/descriptor/<filename>")
def descriptor_file(filename):
    return send_file(os.path.join(app.config['DESCRIPTOR_FOLDER'], filename))

if __name__ == "__main__":
    app.run(debug=True)

