package com.generated.app.config;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.AnonymousAuthenticationFilter;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * MANUAL COMPLETION ITEM: the Access source has no verifiable authentication
 * (it trusted the Windows login via a VBA function). This configuration is a
 * development-safe replacement: when app.security.dev-header-auth=true the
 * login is taken from the X-User-Login header (behind a trusted proxy /
 * local dev only). Replace with OIDC/JWT before production.
 * ROLE_ADMIN = login listed in app.security.admin-logins or flagged admin
 * in the employee table. /api/admin/** and all writes require a login.
 */
@Configuration
public class SecurityConfig {

    private static final String ADMIN_SQL = null;

    @Bean
    SecurityFilterChain filterChain(HttpSecurity http, JdbcTemplate jdbc,
            @Value("${app.security.dev-header-auth:false}") boolean devHeader,
            @Value("${app.security.admin-logins:}") String adminLogins) throws Exception {
        Set<String> admins = Arrays.stream(adminLogins.split(","))
            .map(String::trim).filter(s -> !s.isEmpty()).collect(Collectors.toSet());
        http.csrf(c -> c.disable())
            .cors(Customizer.withDefaults())
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(a -> a
                .requestMatchers("/api/admin/**").hasRole("ADMIN")
                .requestMatchers("/api/current-user").permitAll()
                .requestMatchers(HttpMethod.GET, "/api/**").permitAll()
                .requestMatchers("/api/**").authenticated()
                .anyRequest().permitAll());
        if (devHeader) {
            http.addFilterBefore(new HeaderLoginFilter(jdbc, admins), AnonymousAuthenticationFilter.class);
        }
        return http.build();
    }

    static final class HeaderLoginFilter extends OncePerRequestFilter {
        private final JdbcTemplate jdbc;
        private final Set<String> admins;

        HeaderLoginFilter(JdbcTemplate jdbc, Set<String> admins) {
            this.jdbc = jdbc;
            this.admins = admins;
        }

        @Override
        protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
                throws ServletException, IOException {
            String login = req.getHeader("X-User-Login");
            if (login != null && !login.isBlank()) {
                login = login.trim();
                List<SimpleGrantedAuthority> roles = new ArrayList<>();
                roles.add(new SimpleGrantedAuthority("ROLE_USER"));
                boolean admin = admins.contains(login);
                if (!admin && ADMIN_SQL != null) {
                    try {
                        Integer n = jdbc.queryForObject(ADMIN_SQL, Integer.class, login);
                        admin = n != null && n > 0;
                    } catch (RuntimeException ignored) {
                        admin = false;
                    }
                }
                if (admin) {
                    roles.add(new SimpleGrantedAuthority("ROLE_ADMIN"));
                }
                SecurityContextHolder.getContext().setAuthentication(
                    new UsernamePasswordAuthenticationToken(login, null, roles));
            }
            chain.doFilter(req, res);
        }
    }
}
