from flask import Flask, render_template, request, redirect, send_file, session
import mysql.connector
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

app = Flask(__name__)
app.secret_key = "secret123"

# MYSQL CONNECTION
# MYSQL CONNECTION
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="home_budget",
    port=3306
)

# BUFFERED CURSOR
cursor = db.cursor(buffered=True)

# LOGIN PAGE
@app.route('/')
def login():
    return render_template("login.html")


# REGISTER PAGE
@app.route('/register')
def register():
    return render_template("register.html")


# DASHBOARD
@app.route('/dashboard')
def dashboard():

    username = session.get('username')

    cursor.execute("SELECT COUNT(*) FROM estimations")
    total_estimations = cursor.fetchone()[0]

    return render_template(
        "dashboard.html",
        username=username,
        total_estimations=total_estimations
    )


# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# USER PROFILE PAGE
@app.route('/profile')
def profile():

    if 'username' not in session:
        return redirect('/')

    username = session.get('username')

    sql = "SELECT name,email FROM users WHERE name=%s"
    val = (username,)

    cursor.execute(sql, val)

    user = cursor.fetchone()

    return render_template("profile.html", user=user)


# UPDATE USER PROFILE
@app.route('/update_profile', methods=['POST'])
def update_profile():

    if 'username' not in session:
        return redirect('/')

    # FORM DATA
    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    # CURRENT USER
    current_name = session.get('username')

    # FIND CURRENT USER EMAIL
    sql = "SELECT email FROM users WHERE name=%s"
    val = (current_name,)

    cursor.execute(sql, val)

    old_user = cursor.fetchone()

    if old_user:

        old_email = old_user[0]

        # UPDATE WITH PASSWORD
        if password.strip() != "":

            sql = """
            UPDATE users
            SET name=%s, email=%s, password=%s
            WHERE email=%s
            """

            val = (name, email, password, old_email)

        # UPDATE WITHOUT PASSWORD
        else:

            sql = """
            UPDATE users
            SET name=%s, email=%s
            WHERE email=%s
            """

            val = (name, email, old_email)

        cursor.execute(sql, val)
        db.commit()

        # UPDATE SESSION
        session['username'] = name

    return redirect('/profile')


# ABOUT PAGE
@app.route('/about')
def about():
    return render_template("about.html")


# ESTIMATE PAGE
@app.route('/estimate')
def estimate():
    return render_template("estimate.html")


# MATERIAL GUIDE PAGE
@app.route('/materials')
def materials():
    return render_template("material_guide.html")


# HISTORY PAGE
@app.route('/history')
def history():

    cursor.execute("SELECT * FROM estimations")
    data = cursor.fetchall()

    return render_template("history.html", estimations=data)


# REGISTER USER
@app.route('/register_user', methods=['POST'])
def register_user():

    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    sql = "INSERT INTO users (name,email,password) VALUES (%s,%s,%s)"
    val = (name, email, password)

    cursor.execute(sql, val)
    db.commit()

    return redirect('/')


# LOGIN PROCESS
@app.route('/login', methods=['POST'])
def login_user():

    email = request.form['email']
    password = request.form['password']

    sql = "SELECT * FROM users WHERE email=%s AND password=%s"
    val = (email, password)

    cursor.execute(sql, val)

    user = cursor.fetchone()

    if user:

        session['username'] = user[1]

        return redirect('/dashboard')

    else:

        return "Invalid Email or Password"


# FORGOT PASSWORD PAGE
@app.route('/forgot')
def forgot():
    return render_template("forgot_password.html")


# RECOVER PASSWORD
@app.route('/recover', methods=['POST'])
def recover():

    email = request.form['email']

    sql = "SELECT password FROM users WHERE email=%s"
    val = (email,)

    cursor.execute(sql, val)

    user = cursor.fetchone()

    if user:

        password = user[0]

        return render_template(
            "forgot_password.html",
            password=password
        )

    else:

        return render_template(
            "forgot_password.html",
            message="Email not found"
        )


# CALCULATE ESTIMATION
@app.route('/calculate', methods=['POST'])
def calculate():

    area = int(request.form['area'])
    floors = int(request.form['floors'])
    bedrooms = int(request.form['bedrooms'])
    material = request.form['material']

    if material == "basic":
        cost_per_sqft = 1500

    elif material == "standard":
        cost_per_sqft = 2000

    else:
        cost_per_sqft = 3000

    total_cost = area * floors * cost_per_sqft

    sql = """
    INSERT INTO estimations
    (area,floors,bedrooms,material_type,estimated_cost)
    VALUES (%s,%s,%s,%s,%s)
    """

    val = (
        area,
        floors,
        bedrooms,
        material,
        total_cost
    )

    cursor.execute(sql, val)
    db.commit()

    return render_template(
        "result.html",
        cost=total_cost
    )


# PDF DOWNLOAD
@app.route('/download/<cost>')
def download(cost):

    buffer = io.BytesIO()

    p = canvas.Canvas(buffer, pagesize=letter)

    p.setFont("Helvetica-Bold", 16)
    p.drawString(160, 750, "Home Budget Estimation Report")

    p.setFont("Helvetica", 12)
    p.drawString(
        100,
        700,
        f"Estimated Construction Cost: ₹{cost}"
    )

    p.drawString(
        100,
        670,
        "Generated by Home Budget Estimation System"
    )

    p.drawString(
        100,
        640,
        "Thank you for using our application."
    )

    p.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="budget_report.pdf",
        mimetype='application/pdf'
    )


# HOME LOAN EMI PAGE
@app.route('/loan')
def loan():
    return render_template("loan.html")


# EMI CALCULATION
@app.route('/calculate_emi', methods=['POST'])
def calculate_emi():

    loan_amount = float(request.form['loan_amount'])
    interest = float(request.form['interest'])
    years = int(request.form['years'])

    monthly_interest = interest / (12 * 100)

    months = years * 12

    emi = (
        loan_amount
        * monthly_interest
        * (1 + monthly_interest) ** months
    ) / (
        (1 + monthly_interest) ** months - 1
    )

    emi = round(emi, 2)

    total_payment = emi * months

    total_interest = total_payment - loan_amount

    return render_template(
        "loan.html",
        emi=emi,
        total_payment=round(total_payment, 2),
        total_interest=round(total_interest, 2)
    )


# CLEAR HISTORY
@app.route('/clear_history')
def clear_history():

    cursor.execute("DELETE FROM estimations")
    db.commit()

    return redirect('/history')


# RUN APP
if __name__ == "__main__":
    app.run(debug=True)