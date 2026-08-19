package com.example.interview.service;

import com.example.interview.dto.QuestionDTO;
import com.example.interview.model.*;
import com.example.interview.repository.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.*;

@Service
@RequiredArgsConstructor
@Slf4j
public class InterviewService {

    private final InterviewRepository interviewRepository;
    private final QuestionRepository questionRepository;
    private final AnswerRepository answerRepository;
    private final CandidateRepository candidateRepository;
    private final PythonAIClient pythonAIClient;

    public static final int BASE_QUESTION_COUNT = 5;
    public static final int MAX_QUESTION_COUNT = 15;
    public static final int SKIPPED_THRESHOLD_FOR_EARLY_STOP = 3;
    public static final int VALID_ANSWERS_TO_EXTEND = 3; // if > 3 (i.e. >= 4), extend to MAX

    @Transactional
    public Interview startInterview(Long candidateId) {
        Candidate candidate = candidateRepository.findById(candidateId)
                .orElseThrow(() -> new RuntimeException("Candidate not found"));

        Interview interview = Interview.builder()
                .candidate(candidate)
                .status("IN_PROGRESS")
                .startedAt(LocalDateTime.now())
                .build();
        interview = interviewRepository.save(interview);

        // Generate full question pool via Python AI (up to 15 questions)
        List<String> skills = candidate.getSkills() != null
                ? Arrays.asList(candidate.getSkills().split(","))
                : List.of("General Programming");
        String level = candidate.getLevel() != null ? candidate.getLevel() : "junior";
        int years = candidate.getExperienceYears() != null ? candidate.getExperienceYears() : 0;

        List<Map<String, Object>> generatedQuestions =
                pythonAIClient.generateQuestions(skills, level, years);

        int idx = 0;
        for (Map<String, Object> q : generatedQuestions) {
            Question question = Question.builder()
                    .interview(interview)
                    .skill((String) q.getOrDefault("skill", "General"))
                    .difficulty((String) q.getOrDefault("difficulty", "basic"))
                    .questionText((String) q.get("question"))
                    .idealAnswer((String) q.get("ideal_answer"))
                    .orderIndex(idx++)
                    .build();
            questionRepository.save(question);
        }
        log.info("Interview {} initialized with {} total question pool", interview.getId(), idx);
        return interview;
    }

    public QuestionDTO getNextQuestion(Long interviewId, Long lastQuestionId) {
        List<Question> questions = questionRepository.findByInterviewIdOrderByOrderIndexAsc(interviewId);
        if (questions.isEmpty()) return null;

        List<Answer> answers = answerRepository.findByInterviewId(interviewId);

        long validAnswerCount = 0;
        long skippedCount = 0;
        for (Answer a : answers) {
            String text = a.getCandidateAnswer();
            if (isSkippedAnswer(text)) {
                skippedCount++;
            } else {
                validAnswerCount++;
            }
        }

        // Early termination: if unable to answer 3 questions
        if (skippedCount >= SKIPPED_THRESHOLD_FOR_EARLY_STOP) {
            log.info("Interview {} stopped early due to {} skipped answers", interviewId, skippedCount);
            return null;
        }

        // Dynamic target: Base is 5. If candidate answered > 3, increase to max (15).
        int targetQuestions = (validAnswerCount > VALID_ANSWERS_TO_EXTEND)
                ? Math.min(questions.size(), MAX_QUESTION_COUNT)
                : BASE_QUESTION_COUNT;

        // If target questions reached, finish
        if (answers.size() >= targetQuestions) {
            log.info("Interview {} reached question target {} (answered: {}, valid: {})",
                    interviewId, targetQuestions, answers.size(), validAnswerCount);
            return null;
        }

        if (lastQuestionId == null || lastQuestionId == 0) {
            return toDTO(questions.get(0));
        }

        boolean found = false;
        for (int i = 0; i < questions.size() && i < targetQuestions; i++) {
            Question q = questions.get(i);
            if (found) return toDTO(q);
            if (q.getId().equals(lastQuestionId)) found = true;
        }
        return null;
    }

    @Transactional
    public Answer submitAnswer(Long interviewId, Long questionId,
                               String answerText, String audioPath) {
        Interview interview = interviewRepository.findById(interviewId)
                .orElseThrow(() -> new RuntimeException("Interview not found"));
        Question question = questionRepository.findById(questionId)
                .orElseThrow(() -> new RuntimeException("Question not found"));

        Answer answer = Answer.builder()
                .interview(interview)
                .question(question)
                .candidateAnswer(answerText)
                .audioPath(audioPath)
                .build();
        return answerRepository.save(answer);
    }

    @Transactional
    public Interview completeInterview(Long interviewId) {
        Interview interview = interviewRepository.findById(interviewId)
                .orElseThrow(() -> new RuntimeException("Interview not found"));
        interview.setStatus("COMPLETED");
        interview.setCompletedAt(LocalDateTime.now());
        return interviewRepository.save(interview);
    }

    public Map<String, Object> getInterviewProgress(Long interviewId) {
        List<Question> questions = questionRepository.findByInterviewIdOrderByOrderIndexAsc(interviewId);
        List<Answer> answers = answerRepository.findByInterviewId(interviewId);

        long totalAvailable = questions.size();
        long answeredCount = answers.size();

        long validAnswerCount = 0;
        long skippedCount = 0;
        for (Answer a : answers) {
            String text = a.getCandidateAnswer();
            if (isSkippedAnswer(text)) {
                skippedCount++;
            } else {
                validAnswerCount++;
            }
        }

        // Base is 5 questions. If valid answers > 3, increase to max (15).
        int targetQuestions = (validAnswerCount > VALID_ANSWERS_TO_EXTEND)
                ? (int) Math.min(totalAvailable, MAX_QUESTION_COUNT)
                : BASE_QUESTION_COUNT;

        boolean isComplete = false;
        if (skippedCount >= SKIPPED_THRESHOLD_FOR_EARLY_STOP) {
            isComplete = true;
        } else if (answeredCount >= targetQuestions) {
            isComplete = true;
        }

        Map<String, Object> progress = new HashMap<>();
        progress.put("totalQuestions", (long) targetQuestions);
        progress.put("answeredQuestions", answeredCount);
        progress.put("validAnswers", validAnswerCount);
        progress.put("skippedAnswers", skippedCount);
        progress.put("isComplete", isComplete);
        progress.put("maxQuestions", (long) Math.min(totalAvailable, MAX_QUESTION_COUNT));
        return progress;
    }

    public List<Interview> getCandidateInterviews(Long candidateId) {
        return interviewRepository.findByCandidateId(candidateId);
    }

    public List<Interview> getAllInterviews() {
        return interviewRepository.findAll();
    }

    public Optional<Interview> getInterview(Long id) {
        return interviewRepository.findById(id);
    }

    public List<Question> getInterviewQuestions(Long interviewId) {
        return questionRepository.findByInterviewIdOrderByOrderIndexAsc(interviewId);
    }

    public List<Answer> getInterviewAnswers(Long interviewId) {
        return answerRepository.findByInterviewId(interviewId);
    }

    private boolean isSkippedAnswer(String text) {
        if (text == null || text.trim().isEmpty()) return true;
        String lower = text.trim().toLowerCase();
        return lower.equals("no answer provided") || lower.equals("(no answer provided)");
    }

    private QuestionDTO toDTO(Question q) {
        return QuestionDTO.builder()
                .id(q.getId())
                .skill(q.getSkill())
                .difficulty(q.getDifficulty())
                .questionText(q.getQuestionText())
                .orderIndex(q.getOrderIndex())
                .interviewId(q.getInterview().getId())
                .build();
    }
}
