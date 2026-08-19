import requests
import time

# 1. Login
token = None
for _ in range(15):
    try:
        r = requests.post('http://localhost:8081/api/auth/login', json={'email': 'admin@interview.com', 'password': 'admin123'})
        if r.status_code == 200:
            token = r.json()['token']
            print('Login successful!')
            break
    except Exception:
        pass
    time.sleep(2)

if not token:
    print('Failed to connect to Spring Boot')
    exit(1)

headers = {'Authorization': f'Bearer {token}'}

# 2. Start Interview
start_res = requests.post('http://localhost:8081/api/interview/start', headers=headers)
data = start_res.json()
i_id = data['interviewId']
print(f'Started Interview ID: {i_id}')

# 3. Initial progress check
prog1 = requests.get(f'http://localhost:8081/api/interview/progress/{i_id}', headers=headers).json()
print('Initial Progress:', prog1)
assert prog1['totalQuestions'] == 5, f"Expected 5 initial questions, got {prog1['totalQuestions']}"

# 4. Answer 4 questions with valid answers (> 3 answered)
curr_q = data['firstQuestion']
for q_idx in range(4):
    q_id = curr_q['id']
    ans_res = requests.post('http://localhost:8081/api/interview/answer', headers=headers, data={
        'interviewId': i_id,
        'questionId': q_id,
        'answerText': f'This is a valid technical answer for question {q_idx + 1}.'
    })
    next_res = requests.get(f'http://localhost:8081/api/interview/next/{i_id}?lastQuestionId={q_id}', headers=headers)
    curr_q = next_res.json()
    print(f'Answered Q{q_idx+1} (ID: {q_id}) -> Next: ID {curr_q.get("id")}, Done: {curr_q.get("done")}')

# 5. Check progress after answering > 3 questions
prog2 = requests.get(f'http://localhost:8081/api/interview/progress/{i_id}', headers=headers).json()
print('Adaptive Progress after answering > 3 questions:', prog2)
assert prog2['totalQuestions'] == 15, f"Expected 15 scaled questions, got {prog2['totalQuestions']}"

# 6. Test Early Stop with 3 skips on a new interview
start_res_skip = requests.post('http://localhost:8081/api/interview/start', headers=headers)
skip_id = start_res_skip.json()['interviewId']
skip_curr_q = start_res_skip.json()['firstQuestion']

print(f'\n--- Testing Early Termination on Interview {skip_id} ---')
for skip_idx in range(3):
    sq_id = skip_curr_q['id']
    requests.post('http://localhost:8081/api/interview/answer', headers=headers, data={
        'interviewId': skip_id,
        'questionId': sq_id,
        'answerText': 'No answer provided'
    })
    next_skip_res = requests.get(f'http://localhost:8081/api/interview/next/{skip_id}?lastQuestionId={sq_id}', headers=headers)
    skip_curr_q = next_skip_res.json()
    print(f'Skipped Q{skip_idx+1} (ID: {sq_id}) -> Next response: {skip_curr_q}')

prog_skip = requests.get(f'http://localhost:8081/api/interview/progress/{skip_id}', headers=headers).json()
print('Progress after 3 skips (isComplete should be True):', prog_skip)
assert prog_skip['isComplete'] == True, "Expected interview to be complete after 3 skips!"

print('\nALL ADAPTIVE INTERVIEW RULES VERIFIED SUCCESSFULLY!')
