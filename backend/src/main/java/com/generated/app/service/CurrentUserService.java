package com.generated.app.service;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;
import java.util.Optional;

/** No Access query referenced the current user; returns the login only. */
@Service
public class CurrentUserService {

    private final JdbcTemplate jdbc;

    public CurrentUserService(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    /** Login of the authenticated principal (replaces the VBA user-name function). */
    public Optional<String> currentLogin() {
        Authentication a = SecurityContextHolder.getContext().getAuthentication();
        if (a == null || !a.isAuthenticated() || "anonymousUser".equals(a.getName())) {
            return Optional.empty();
        }
        return Optional.of(a.getName());
    }

    public Optional<Map<String, Object>> findByLogin(String login) {
        return Optional.empty();
    }

    public Optional<Map<String, Object>> currentUser() {
        return currentLogin().flatMap(this::findByLogin);
    }
}
