import html
from flask import Flask, jsonify
from studentvue import StudentVue
from flask_cors import CORS
from flask import request

app = Flask(__name__)
CORS(app)

app.config['CORS_HEADERS'] = 'Content-Type'


@app.route('/')
def home_callback():
    return jsonify({"message": "OK!"}), 200

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    sv = StudentVue(username, password)
    if sv.get_gradebook().get("RT_ERROR"):
        return jsonify({"error": "Invalid username or password."}), 401

    marks = []

    for report_period in [0,1,2,3]:
        courses = []
        for course in sv.get_gradebook(report_period=report_period)["Gradebook"]["Courses"]["Course"]:
            categories = {}
            assignments = []


            mark = course["Marks"].get("Mark")
            if mark is None:
                courses.append({
                    "name": course["@CourseName"],
                    "categories": {"TOTAL": {"weight": 1.0}},
                    "assignments": assignments,
                    "missing": 0,
                    "isScale100": True
                })
                continue

            weighted = bool(mark["GradeCalculationSummary"].get("AssignmentGradeCalc"))

            if not weighted:
                categories["TOTAL"] = {"weight": 1.0}

            else:
                possible_categories = mark["GradeCalculationSummary"]["AssignmentGradeCalc"]
                if type(possible_categories) != list:
                    categories[possible_categories["@Type"]] = {
                        "weight": float(possible_categories["@Weight"].strip("%")) / 100}

                else:
                    for x in mark["GradeCalculationSummary"]["AssignmentGradeCalc"]:
                        if x["@Type"] != "TOTAL":
                            categories[x["@Type"]] = {"weight": float(x["@Weight"].strip("%")) / 100}

            missing = 0

            assignment_array = mark["Assignments"].get("Assignment", [])
            if not isinstance(assignment_array, list) and assignment_array is not None:
                assignment_array = [assignment_array]

            for x in assignment_array:
                try:
                    notes = str(x["@Notes"])
                    if "not for grading" in notes.lower():
                        continue

                    if "missing" in notes.lower():
                        missing += 1

                    if not weighted or (weighted and x["@Type"] in categories):
                        possible = x.get("@PointPossible")
                        if possible is None or possible == "":
                            possible = x["@Points"].replace(" Points Possible", "")
                            if possible.strip().endswith("/"):
                                possible = 0
                            elif "." in possible:
                                possible = float(possible)
                            elif possible != "":
                                possible = int(possible)

                        if possible != "":
                            assignments.append({
                                "id": x["@GradebookID"],
                                "name": html.unescape(x["@Measure"]),
                                "category": "TOTAL" if not weighted else x["@Type"],
                                "points": 0 if x.get("@Point") == "" else x.get("@Point"),
                                "possible": possible,
                                "deleted": False,
                                "notes": notes
                            })

                except Exception as e:
                    print(e, x["@Measure"], course["@CourseName"])
                    continue

            score_raw = float(course["Marks"]["Mark"]["@CalculatedScoreRaw"])
            courses.append({
                "name": course["@CourseName"],
                "categories": categories,
                "assignments": assignments,
                "missing": missing,
                "isScale100": score_raw > 6 or score_raw == 0.0
            })

        marks.append(courses)

    periods = ["Quarter 1", "Semester 1 Final", "Quarter 3", "Semester 2 Final"]
    reporting_period = periods.index(sv.get_gradebook()["Gradebook"]["ReportingPeriod"]["@GradePeriod"])

    return jsonify({"marks": marks, "reportingPeriod": reporting_period}), 200

if __name__ == '__main__':
    app.run(host="0.0.0.0", debug=True)