from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
import os, re
from PyPDF2 import PdfReader
import docx
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from datetime import datetime

app = Flask(__name__)

# ✅ Define the upload folder
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ✅ MySQL configuration
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:nidhisha@localhost/aegismatch"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
nlp = spacy.load("en_core_web_sm")

# 🔹 Job model
class Job(db.Model):
    __tablename__ = "jobs"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    skills = db.Column(db.Text, nullable=False)

    def to_dict(self):
        return {"title": self.title, "skills": self.skills}

# 🔹 Resume model
class Resume(db.Model):
    __tablename__ = "resumes"
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200))
    content = db.Column(db.Text)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"))
    job = db.relationship("Job", backref=db.backref("resumes", lazy=True))

# 🔹 Recommendation mapping
recommendations_map = {
    "python": "Coursera: Python for Everybody",
    "sql": "Udemy: SQL Bootcamp",
    "java": "Oracle: Java SE Certification",
    "c++": "Udemy: C++ Fundamentals",
    "flask": "Udemy: Flask Web Development",
    "react": "FreeCodeCamp: React Basics",
    "docker": "Pluralsight: Docker Deep Dive",
    "tensorflow": "Coursera: TensorFlow Developer",
    "scikit-learn": "DataCamp: Machine Learning with scikit-learn",
    "pandas": "DataCamp: Data Analysis with Pandas",
    "tableau": "Tableau Official Training",
    "matplotlib": "Kaggle: Data Visualization with Matplotlib",
    "r": "Coursera: R Programming",
    "javascript": "Udemy: Modern JavaScript Bootcamp"
}

# 🔹 Extract text
def extract_text_from_resume(file_path):
    text = ""
    if file_path.endswith(".pdf"):
        reader = PdfReader(file_path)
        for page in reader.pages:
            if page.extract_text():
                text += page.extract_text()
    elif file_path.endswith(".docx"):
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    elif file_path.endswith(".txt"):
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
    return text.lower()

# 🔹 NLP preprocessing
def preprocess_resume_text(text):
    doc = nlp(text)
    tokens = [token.lemma_.lower() for token in doc if not token.is_stop and token.is_alpha]
    predefined_skills = set(recommendations_map.keys())
    extracted_skills = [t for t in tokens if t in predefined_skills]

    education, certifications, job_titles = [], [], []
    for ent in doc.ents:
        if any(keyword in ent.text.lower() for keyword in ["b.tech", "mca", "mba", "msc", "bsc", "phd", "university", "college"]):
            education.append(ent.text)
        if "certified" in ent.text.lower() or "certificate" in ent.text.lower():
            certifications.append(ent.text)
        if any(keyword in ent.text.lower() for keyword in ["engineer", "developer", "analyst", "manager", "designer", "consultant"]):
            job_titles.append(ent.text)

    return {
        "tokens": tokens,
        "skills": extracted_skills,
        "education": list(set(education)),
        "certifications": list(set(certifications)),
        "job_titles": list(set(job_titles))
    }

# 🔹 Semantic similarity
def compute_similarity(resume_text, job_text):
    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform([resume_text, job_text])
    similarity = cosine_similarity(vectors[0], vectors[1])
    return round(similarity[0][0] * 100, 2)

# 🔹 Skill gap + recommendations
def analyze_resume(resume_text, job_skills):
    matched, missing, recs = [], [], []
    skills_list = [s.strip().lower() for s in job_skills.split(",") if s.strip()]

    processed = preprocess_resume_text(resume_text)
    resume_tokens = set(processed["tokens"]) | set(processed["skills"])

    for skill in skills_list:
        if skill in resume_tokens:
            matched.append(skill)
        else:
            missing.append(skill)
            if skill in recommendations_map:
                recs.append(recommendations_map[skill])

    skill_score = (len(matched) / len(skills_list)) * 100 if skills_list else 0
    semantic_score = compute_similarity(resume_text, " ".join(skills_list))
    final_score = round((skill_score * 0.6 + semantic_score * 0.4), 2)

    return final_score, matched, missing, recs, processed["education"], processed["certifications"], processed["job_titles"]

# 🔹 Helper: Fetch jobs
def get_jobs():
    return [job.to_dict() for job in Job.query.all()]

# 🔹 Routes
@app.route("/")
def dashboard():
    return render_template("dashboard.html", job_postings=get_jobs())

@app.route("/add_job", methods=["POST"])
def add_job():
    title = request.form.get("job_title")
    skills = request.form.get("skills")
    if title and skills:
        new_job = Job(title=title, skills=skills)
        db.session.add(new_job)
        db.session.commit()
    return redirect(url_for("dashboard"))

@app.route("/candidate")
def candidate():
    return render_template("candidate.html", job_postings=get_jobs())

@app.route("/results", methods=["POST"])
def results():
    resume_text = ""
    filename = ""

    if "resume-file" in request.files and request.files["resume-file"].filename != "":
        file = request.files["resume-file"]
        file_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(file_path)
        resume_text = extract_text_from_resume(file_path)
        filename = file.filename
    elif "resume-text" in request.form and request.form["resume-text"].strip() != "":
        resume_text = request.form["resume-text"].lower()
        filename = "Pasted Resume Text"
    else:
        return render_template("candidate.html", job_postings=get_jobs(), error="No resume provided")

    bias_mode = request.form.get("bias_mode") == "true"
    if bias_mode:
        resume_text = re.sub(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b", "Candidate", resume_text)
        resume_text = re.sub(r"\S+@\S+", "[email hidden]", resume_text)

    selected_job_title = request.form.get("job")
    selected_job = Job.query.filter_by(title=selected_job_title).first()

    results = {}
    if selected_job:
        new_resume = Resume(filename=filename, content=resume_text, job=selected_job)
        db.session.add(new_resume)
        db.session.commit()

        score, matched, missing, recs, edu, certs, titles = analyze_resume(resume_text, selected_job.skills)
        results[selected_job.title] = {
            "score": score,
            "matched": matched,
            "missing": missing,
            "recommendations": recs,
            "education": edu,
            "certifications": certs,
            "job_titles": titles
        }

    return render_template(
        "candidate.html",
        job_postings=get_jobs(),
        filename=filename,
        resume_text=resume_text,
        results=results
    )



# 🔹 Recruiter Dashboard Route
@app.route("/recruiter")
def recruiter_dashboard():
    jobs = Job.query.all()
    return render_template("recruiter.html", jobs=jobs, analyze_resume=analyze_resume)

# 🔹 PDF Download Route
from flask import make_response
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

@app.route("/download_report/<int:resume_id>")
def download_report(resume_id):
    resume = Resume.query.get_or_404(resume_id)
    job = resume.job

    score, matched, missing, recs, edu, certs, titles = analyze_resume(resume.content, job.skills)

    # Create PDF in memory
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("Resume Analysis Report")

    pdf.drawString(100, 750, f"Resume Report - {resume.filename}")
    pdf.drawString(100, 730, f"Job Title: {job.title}")
    pdf.drawString(100, 710, f"Uploaded At: {resume.uploaded_at}")
    pdf.drawString(100, 690, f"Score: {score}%")

    pdf.drawString(100, 670, f"Matched Skills: {', '.join(matched)}")
    pdf.drawString(100, 650, f"Missing Skills: {', '.join(missing)}")
    pdf.drawString(100, 630, f"Recommendations: {', '.join(recs)}")

    pdf.showPage()
    pdf.save()

    buffer.seek(0)
    response = make_response(buffer.read())
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"attachment; filename=resume_{resume.id}_report.pdf"
    return response

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
 