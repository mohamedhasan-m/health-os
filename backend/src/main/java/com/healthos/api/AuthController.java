package com.healthos.api;

import com.healthos.config.JwtService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/auth")
public class AuthController {
    private final JdbcTemplate jdbc;
    private final PasswordEncoder encoder;
    private final JwtService jwtService;

    public AuthController(JdbcTemplate jdbc, PasswordEncoder encoder, JwtService jwtService) {
        this.jdbc = jdbc;
        this.encoder = encoder;
        this.jwtService = jwtService;
    }

    public record LoginRequest(@Email @NotBlank String email, @NotBlank String password) {}
    public record RegisterRequest(
            @Email @NotBlank String email,
            @NotBlank String password,
            @NotBlank String fullName,
            String preferredLang
    ) {}

    @PostMapping("/login")
    public ResponseEntity<?> login(@Valid @RequestBody LoginRequest req) {
        var rows = jdbc.queryForList(
                "SELECT id, email, password_hash, full_name, preferred_lang FROM users WHERE email = ? AND is_active = TRUE",
                req.email().toLowerCase()
        );
        if (rows.isEmpty()) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Map.of("error", "Invalid credentials"));
        }
        var u = rows.getFirst();
        if (!encoder.matches(req.password(), String.valueOf(u.get("password_hash")))) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Map.of("error", "Invalid credentials"));
        }
        UUID userId = (UUID) u.get("id");
        List<String> roles = jdbc.queryForList(
                "SELECT r.name FROM roles r JOIN user_roles ur ON ur.role_id = r.id WHERE ur.user_id = ?",
                String.class, userId
        );
        String token = jwtService.issueToken(userId.toString(), req.email(), roles);
        audit(userId, roles.isEmpty() ? "USER" : roles.getFirst(), "LOGIN", "USER", userId.toString());
        return ResponseEntity.ok(Map.of(
                "accessToken", token,
                "userId", userId.toString(),
                "fullName", u.get("full_name"),
                "preferredLang", u.get("preferred_lang"),
                "roles", roles
        ));
    }

    @PostMapping("/register")
    public ResponseEntity<?> register(@Valid @RequestBody RegisterRequest req) {
        UUID userId = UUID.randomUUID();
        String lang = "ta".equals(req.preferredLang()) ? "ta" : "en";
        jdbc.update(
                "INSERT INTO users (id, email, password_hash, full_name, preferred_lang) VALUES (?, ?, ?, ?, ?)",
                userId, req.email().toLowerCase(), encoder.encode(req.password()), req.fullName(), lang
        );
        UUID roleId = jdbc.queryForObject("SELECT id FROM roles WHERE name = 'PATIENT'", UUID.class);
        jdbc.update("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", userId, roleId);
        UUID patientId = UUID.randomUUID();
        String healthId = "SYN-ABHA-" + userId.toString().substring(0, 8).toUpperCase();
        jdbc.update("INSERT INTO patients (id, user_id, health_id) VALUES (?, ?, ?)", patientId, userId, healthId);
        jdbc.update("INSERT INTO patient_profiles (patient_id) VALUES (?)", patientId);
        jdbc.update("INSERT INTO medical_records (patient_id, summary) VALUES (?, ?)", patientId, "Initial record");
        return ResponseEntity.status(HttpStatus.CREATED).body(Map.of(
                "userId", userId.toString(),
                "patientId", patientId.toString(),
                "healthId", healthId
        ));
    }

    @GetMapping("/me")
    public ResponseEntity<?> me(Authentication auth) {
        return ResponseEntity.ok(Map.of("userId", auth.getName(), "authorities", auth.getAuthorities()));
    }

    private void audit(UUID actorId, String role, String action, String resType, String resId) {
        jdbc.update(
                "INSERT INTO audit_logs (actor_user_id, actor_role, action, resource_type, resource_id) VALUES (?, ?, ?, ?, ?)",
                actorId, role, action, resType, resId
        );
    }
}
