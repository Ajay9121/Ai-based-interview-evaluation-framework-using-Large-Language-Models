package com.example.interview.config;

import com.example.interview.model.Candidate;
import com.example.interview.repository.CandidateRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;

@Component
@RequiredArgsConstructor
@Slf4j
public class DataInitializer implements CommandLineRunner {

    private final CandidateRepository candidateRepository;
    private final PasswordEncoder passwordEncoder;

    @Override
    public void run(String... args) {
        // Ensure default Admin user exists in DB
        String adminEmail = "admin@interview.com";
        if (!candidateRepository.existsByEmail(adminEmail)) {
            Candidate admin = Candidate.builder()
                    .name("Admin User")
                    .email(adminEmail)
                    .password(passwordEncoder.encode("admin123"))
                    .role("ADMIN")
                    .createdAt(LocalDateTime.now())
                    .updatedAt(LocalDateTime.now())
                    .build();
            candidateRepository.save(admin);
            log.info("Default admin user created: {}", adminEmail);
        }
    }
}
