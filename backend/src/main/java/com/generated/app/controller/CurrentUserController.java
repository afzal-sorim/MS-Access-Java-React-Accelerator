package com.generated.app.controller;

import com.generated.app.service.CurrentUserService;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/current-user")
public class CurrentUserController {

    private final CurrentUserService service;

    public CurrentUserController(CurrentUserService service) {
        this.service = service;
    }

    /** 401 when anonymous, 404 when the login has no employee row. */
    @GetMapping
    public ResponseEntity<Map<String, Object>> get() {
        var login = service.currentLogin();
        if (login.isEmpty()) {
            return ResponseEntity.status(401).build();
        }
        var row = service.findByLogin(login.get());
        if (row.isEmpty()) {
            return ResponseEntity.notFound().build();
        }
        Authentication a = SecurityContextHolder.getContext().getAuthentication();
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("login", login.get());
        body.put("roles", a.getAuthorities().stream().map(GrantedAuthority::getAuthority).toList());
        body.put("record", row.get());
        return ResponseEntity.ok(body);
    }
}
