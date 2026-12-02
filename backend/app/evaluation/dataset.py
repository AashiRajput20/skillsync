"""Evaluation queries with hand-labelled relevant jobs.

Labelling rule, applied from the job text in scripts/job_data.py BEFORE any
retrieval was run: a job is relevant if its main duties or required skills directly
match what the query describes. Each entry is {job_id: expected_title}. The titles
are checked against the database before every run, so a wrong id cannot silently
corrupt the results. Do not edit labels after seeing scores.
"""

EVAL_QUERIES = [
    {
        "id": "q01",
        "query": "I want to train and deploy machine learning models",
        "relevant": {6: "Machine Learning Engineer", 20: "NLP Engineer", 19: "Data Scientist"},
    },
    {
        "id": "q02",
        "query": "building native apps for iPhone and Android phones",
        "relevant": {10: "Android Developer", 11: "iOS Developer"},
    },
    {
        "id": "q03",
        "query": "keep large production systems available and respond to outages",
        "relevant": {
            9: "Site Reliability Engineer",
            8: "DevOps Engineer",
            27: "Platform Engineer",
        },
    },
    {
        "id": "q04",
        "query": "build React web interfaces",
        "relevant": {
            4: "Frontend Developer (React)",
            21: "Junior Frontend Developer",
            5: "Full Stack Engineer",
            31: "Senior Full Stack Engineer",
        },
    },
    {
        "id": "q05",
        "query": "Solidity and Ethereum decentralized finance",
        "relevant": {25: "Smart Contract Developer"},
    },
    {
        "id": "q06",
        "query": "data pipelines, dashboards and analytics with SQL",
        "relevant": {7: "Data Engineer", 19: "Data Scientist", 26: "Data Analyst Intern"},
    },
    {
        "id": "q07",
        "query": "internship for a student learning Python",
        "relevant": {12: "Software Engineering Intern", 26: "Data Analyst Intern"},
    },
    {
        "id": "q08",
        "query": "find security vulnerabilities and do penetration testing",
        "relevant": {15: "Application Security Engineer"},
    },
    {
        "id": "q09",
        "query": "firmware and low-level systems programming",
        "relevant": {23: "Embedded Software Engineer", 32: "Rust Systems Engineer"},
    },
    {
        "id": "q10",
        "query": "manage a team of engineers and mentor them",
        "relevant": {18: "Engineering Manager", 17: "Staff Software Engineer"},
    },
    {
        "id": "q11",
        "query": "automated testing of web and API applications",
        "relevant": {13: "QA Automation Engineer"},
    },
    {
        "id": "q12",
        "query": "enterprise backend development in Java or C# on .NET",
        "relevant": {16: "Java Backend Developer", 29: ".NET Developer"},
    },
    {
        "id": "q13",
        "query": "natural language processing with transformer models",
        "relevant": {20: "NLP Engineer"},
    },
    {
        "id": "q14",
        "query": "create video games with Unity",
        "relevant": {24: "Gameplay Programmer"},
    },
    {
        "id": "q15",
        "query": "write tutorials and API documentation for developers",
        "relevant": {30: "Developer Advocate (Part-time)"},
    },
    {
        "id": "q16",
        "query": "Node.js and Express backend APIs",
        "relevant": {22: "Node.js Backend Developer", 5: "Full Stack Engineer"},
    },
    {
        "id": "q17",
        "query": "Python backend using FastAPI or Django",
        "relevant": {2: "Backend Engineer (FastAPI)", 1: "Junior Python Developer"},
    },
]