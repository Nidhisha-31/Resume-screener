from flask import Flask, request, render_template, send_file, url_for
import PyPDF2
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

app = Flask(__name__)
nlp = spacy.load("en_core_web_sm")

def extract_text(file):
    text = ""
    if file.filename.endswith('.pdf'):
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text += page.extract_text()
    else:
        text = file.read().decode('utf-8', errors='ignore')
    return text

def extract_skills(text):
    skills_list = ["Python", "Java", "C++", "SQL", "HTML", "CSS", "JavaScript",
                   "Machine Learning", "Data Analysis", "Communication", "Leadership"]
    return [skill for skill in skills_list if skill.lower() in text.lower()]

def recommend_courses(missing_skills):
    recommendations = {
        "Python": "Enroll in 'Python for Everybody' (Coursera)",
        "Java": "Try 'Java Programming Masterclass' (Udemy)",
        "C++": "Take 'C++ Fundamentals' (Pluralsight)",
        "SQL": "Learn 'SQL for Data Science' (Coursera)",
        "HTML": "Study 'HTML5 Basics' (freeCodeCamp)",
        "CSS": "Practice 'Responsive Web Design' (freeCodeCamp)",
        "JavaScript": "Complete 'JavaScript Essentials' (Codecademy)",
        "Machine Learning": "Join 'Machine Learning' by Andrew Ng (Coursera)",
        "Data Analysis": "Do 'Data Analysis with Python' (IBM SkillsBuild)",
        "Communication": "Take 'Effective Communication Skills' (LinkedIn Learning)",
        "Leadership": "Enroll in 'Leadership Principles' (Harvard Online)"
    }
    return [f"{skill}: {recommendations[skill]}" for skill in missing_skills if skill in recommendations]

@app.route('/')
def home():
    return render_template("upload.html")

@app.route('/upload', methods=['POST'])
def upload_files():
    resume_file = request.files['resume']
    job_file = request.files['jobdesc']

    resume_text = extract_text(resume_file)
    job_text = extract_text(job_file)

    vectorizer = TfidfVectorizer().fit([resume_text, job_text])
    vectors = vectorizer.transform([resume_text, job_text])
    similarity = cosine_similarity(vectors[0], vectors[1])[0][0] * 100

    resume_skills = extract_skills(resume_text)
    job_skills = extract_skills(job_text)
    missing_skills = [s for s in job_skills if s not in resume_skills]
    suggested_courses = recommend_courses(missing_skills)

    return render_template("results.html",
                           resume=resume_text,
                           job=job_text,
                           similarity=round(similarity, 2),
                           resume_skills=resume_skills,
                           job_skills=job_skills,
                           missing_skills=missing_skills,
                           suggested_courses=suggested_courses)

@app.route('/download_report', methods=['POST'])
def download_report():
    resume_text = request.form['resume']
    job_text = request.form['job']
    similarity = request.form['similarity']
    resume_skills = request.form.getlist('resume_skills')
    job_skills = request.form.getlist('job_skills')
    missing_skills = request.form.getlist('missing_skills')
    suggested_courses = request.form.getlist('suggested_courses')

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setFont("Helvetica", 12)

    pdf.drawString(50, 750, "Resume Analysis Report")
    pdf.drawString(50, 730, f"Similarity Score: {similarity}%")

    y = 710
    pdf.drawString(50, y, "Skills in Resume:")
    for skill in resume_skills:
        y -= 20
        pdf.drawString(70, y, f"- {skill}")

    y -= 40
    pdf.drawString(50, y, "Skills Required in Job:")
    for skill in job_skills:
        y -= 20
        pdf.drawString(70, y, f"- {skill}")

    y -= 40
    pdf.drawString(50, y, "Missing Skills:")
    for skill in missing_skills:
        y -= 20
        pdf.drawString(70, y, f"- {skill}")

    y -= 40
    pdf.drawString(50, y, "Recommended Courses:")
    for course in suggested_courses:
        y -= 20
        pdf.drawString(70, y, f"- {course}")

    pdf.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="resume_report.pdf", mimetype="application/pdf")

if __name__ == "__main__":
    app.run(debug=True)
