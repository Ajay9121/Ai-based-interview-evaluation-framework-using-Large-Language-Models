package com.example.interview.controller;

import com.example.interview.model.*;
import com.example.interview.repository.ResultRepository;
import com.example.interview.service.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/admin")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
@Slf4j
public class AdminController {

    private final CandidateService candidateService;
    private final InterviewService interviewService;
    private final EvaluationService evaluationService;
    private final ResultRepository resultRepository;

    @GetMapping("/candidates")
    public ResponseEntity<?> getAllCandidates() {
        List<Candidate> candidates = candidateService.findAllCandidates();
        return ResponseEntity.ok(candidates.stream()
                .filter(c -> !"ADMIN".equals(c.getRole()))
                .map(c -> {
                    Map<String, Object> map = new HashMap<>();
                    map.put("id", c.getId());
                    map.put("name", c.getName() != null ? c.getName() : "");
                    map.put("email", c.getEmail() != null ? c.getEmail() : "");
                    map.put("skills", c.getSkills() != null ? c.getSkills() : "");
                    map.put("level", c.getLevel() != null ? c.getLevel() : "N/A");
                    map.put("experienceYears", c.getExperienceYears() != null ? c.getExperienceYears() : 0);
                    return map;
                }).toList());
    }

    @GetMapping("/interviews")
    public ResponseEntity<?> getAllInterviews() {
        List<Interview> interviews = interviewService.getAllInterviews();
        return ResponseEntity.ok(interviews.stream().map(i -> {
            Map<String, Object> map = new HashMap<>();
            map.put("id", i.getId());
            map.put("candidateId", i.getCandidate() != null ? i.getCandidate().getId() : null);
            map.put("candidateName", i.getCandidate() != null ? i.getCandidate().getName() : "Unknown");
            map.put("status", i.getStatus() != null ? i.getStatus() : "PENDING");
            map.put("createdAt", i.getCreatedAt() != null ? i.getCreatedAt().toString() : "");
            return map;
        }).toList());
    }

    @GetMapping("/interview/{interviewId}/detail")
    public ResponseEntity<?> getInterviewDetail(@PathVariable Long interviewId) {
        var interview = interviewService.getInterview(interviewId)
                .orElseThrow(() -> new RuntimeException("Interview not found"));
        List<Question> questions = interviewService.getInterviewQuestions(interviewId);
        List<Answer> answers = interviewService.getInterviewAnswers(interviewId);

        Map<Long, Answer> answerMap = new HashMap<>();
        answers.forEach(a -> answerMap.put(a.getQuestion().getId(), a));

        List<Map<String, Object>> qaList = questions.stream().map(q -> {
            Answer ans = answerMap.get(q.getId());
            Map<String, Object> qaMap = new HashMap<>();
            qaMap.put("questionId", q.getId());
            qaMap.put("questionText", q.getQuestionText() != null ? q.getQuestionText() : "");
            qaMap.put("idealAnswer", q.getIdealAnswer() != null ? q.getIdealAnswer() : "");
            qaMap.put("difficulty", q.getDifficulty() != null ? q.getDifficulty() : "");
            qaMap.put("skill", q.getSkill() != null ? q.getSkill() : "");
            qaMap.put("candidateAnswer", ans != null && ans.getCandidateAnswer() != null ? ans.getCandidateAnswer() : "");
            qaMap.put("similarityScore", ans != null ? ans.getSimilarityScore() : 0.0);
            qaMap.put("audioPath", ans != null && ans.getAudioPath() != null ? ans.getAudioPath() : "");
            return qaMap;
        }).toList();

        var result = evaluationService.getResult(interviewId);

        Map<String, Object> response = new HashMap<>();
        response.put("interviewId", interviewId);
        response.put("candidateName", interview.getCandidate() != null ? interview.getCandidate().getName() : "Unknown");
        response.put("status", interview.getStatus() != null ? interview.getStatus() : "PENDING");
        response.put("qaList", qaList);

        if (result.isPresent()) {
            Result r = result.get();
            Map<String, Object> resultMap = new HashMap<>();
            resultMap.put("finalScore", r.getFinalScore());
            resultMap.put("recommendation", r.getRecommendation() != null ? r.getRecommendation() : "");
            resultMap.put("strengths", r.getStrengths() != null ? r.getStrengths() : "");
            resultMap.put("areasForImprovement", r.getAreasForImprovement() != null ? r.getAreasForImprovement() : "");
            response.put("result", resultMap);
        } else {
            response.put("result", new HashMap<>());
        }

        return ResponseEntity.ok(response);
    }

    @PutMapping("/result/{interviewId}/override")
    public ResponseEntity<?> overrideResult(
            @PathVariable Long interviewId,
            @RequestBody Map<String, Object> body) {
        Double score = body.containsKey("score")
                ? ((Number) body.get("score")).doubleValue() : null;
        String recommendation = (String) body.get("recommendation");
        Result result = evaluationService.updateResultOverride(interviewId, score, recommendation);
        Map<String, Object> map = new HashMap<>();
        map.put("message", "Result updated");
        map.put("finalScore", result.getFinalScore());
        map.put("recommendation", result.getRecommendation());
        return ResponseEntity.ok(map);
    }

    @PostMapping("/interview/{interviewId}/evaluate")
    public ResponseEntity<?> triggerEvaluation(@PathVariable Long interviewId) {
        evaluationService.evaluateInterview(interviewId);
        return ResponseEntity.ok(Map.of("message", "Evaluation triggered for interview " + interviewId));
    }

    @GetMapping("/results")
    public ResponseEntity<?> getAllResults() {
        List<Result> results = evaluationService.getAllResults();
        return ResponseEntity.ok(results.stream().map(r -> {
            Map<String, Object> map = new HashMap<>();
            map.put("interviewId", r.getInterview() != null ? r.getInterview().getId() : null);
            map.put("candidateName", r.getCandidate() != null ? r.getCandidate().getName() : "Unknown");
            map.put("finalScore", r.getFinalScore());
            map.put("recommendation", r.getRecommendation() != null ? r.getRecommendation() : "");
            map.put("createdAt", r.getCreatedAt() != null ? r.getCreatedAt().toString() : "");
            return map;
        }).toList());
    }
}
