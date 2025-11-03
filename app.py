from flask import Flask, render_template, request, send_file
import pandas as pd
import io

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/results', methods=['POST'])
def results():
    if 'file' not in request.files:
        return "No file uploaded", 400

    file = request.files['file']
    if file.filename == '':
        return "No file selected", 400

    df = pd.read_csv(file)

    required_cols = [
        'Applicant ID', 'Name', 'Age', 'Income', 'Credit Score',
        'Loan Amount', 'Existing Loans', 'Late Payments', 'Debt'
    ]
    for col in required_cols:
        if col not in df.columns:
            return f"CSV must contain these columns: {', '.join(required_cols)}", 400

    # Score normalization
    df['Score%'] = ((df['Credit Score'] / 850) * 100).round(2)

    def status(score):
        if score >= 80:
            return 'Approved'
        elif score >= 70:
            return 'Waiting'
        else:
            return 'Declined'

    df['Status'] = df['Score%'].apply(status)
    df = df.sort_values(by='Score%', ascending=False).reset_index(drop=True)
    df['Rank'] = df.index + 1

    # Store in session variable-like structure
    global analyzed_data
    analyzed_data = df.copy()

    # Split sections
    top10 = df.head(10).to_dict(orient='records')
    bottom5 = df.tail(5).to_dict(orient='records')
    waiting = df[df['Status'] == 'Waiting'].head(5).to_dict(orient='records')

    return render_template(
        'results.html',
        top10=top10,
        bottom5=bottom5,
        waiting=waiting
    )


@app.route('/download')
def download():
    global analyzed_data
    if analyzed_data is None or analyzed_data.empty:
        return "No analyzed data available", 400

    # Save to a BytesIO buffer (in memory)
    output = io.BytesIO()
    analyzed_data.to_csv(output, index=False)
    output.seek(0)

    return send_file(
        output,
        mimetype='text/csv',
        as_attachment=True,
        download_name='credit_analysis_results.csv'
    )


if __name__ == '__main__':
    analyzed_data = pd.DataFrame()  # global store
    app.run(debug=True)
