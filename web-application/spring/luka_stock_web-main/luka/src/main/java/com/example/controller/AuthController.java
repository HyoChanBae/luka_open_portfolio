package com.example.controller;

import com.example.auth.LoginSession;
import com.example.auth.UserAccount;
import com.example.service.AuthService;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

@Controller
public class AuthController {
    private static final java.util.logging.Logger LOG = java.util.logging.Logger.getLogger(AuthController.class.getName());
    private final AuthService authService;

    public AuthController(AuthService authService) {
        this.authService = authService;
    }

    @GetMapping("/login")
    public String loginForm() {
        if (LoginSession.isLoggedIn()) {
            return "redirect:/dashboard";
        }
        return "login";
    }

    @PostMapping("/login")
    public String login(
            @RequestParam(value = "userId", required = false) String userId,
            @RequestParam(value = "password", required = false) String password,
            HttpServletRequest request,
            RedirectAttributes redirectAttributes
    ) {
        try {
            UserAccount account = authService.login(userId, password);
            LoginSession.save(request, account);
            return "redirect:/dashboard";
        } catch (IllegalArgumentException ex) {
            redirectAttributes.addFlashAttribute("error", ex.getMessage());
            redirectAttributes.addFlashAttribute("userId", userId == null ? "" : userId.trim());
            return "redirect:/login";
        }
    }

    @GetMapping("/signup")
    public String signupForm() {
        if (LoginSession.isLoggedIn()) {
            return "redirect:/dashboard";
        }
        return "signup";
    }

    @PostMapping("/signup")
    public String signup(
            @RequestParam(value = "userId", required = false) String userId,
            @RequestParam(value = "password", required = false) String password,
            @RequestParam(value = "passwordConfirm", required = false) String passwordConfirm,
            @RequestParam(value = "displayName", required = false) String displayName,
            @RequestParam(value = "email", required = false) String email,
            HttpServletRequest request,
            RedirectAttributes redirectAttributes
    ) {
        try {
            UserAccount account = authService.signup(userId, password, passwordConfirm, displayName, email);
            LoginSession.save(request, account);
            return "redirect:/dashboard";
        } catch (IllegalArgumentException ex) {
            redirectAttributes.addFlashAttribute("error", ex.getMessage());
            redirectAttributes.addFlashAttribute("userId", userId == null ? "" : userId.trim());
            redirectAttributes.addFlashAttribute("displayName", displayName == null ? "" : displayName.trim());
            redirectAttributes.addFlashAttribute("email", email == null ? "" : email.trim());
            return "redirect:/signup";
        } catch (DataAccessException ex) {
            LOG.log(java.util.logging.Level.SEVERE, "회원가입 DB 저장 실패", ex);
            redirectAttributes.addFlashAttribute("error", "가입 정보를 저장하지 못했습니다. 잠시 후 다시 시도해 주세요.");
            redirectAttributes.addFlashAttribute("userId", userId == null ? "" : userId.trim());
            redirectAttributes.addFlashAttribute("displayName", displayName == null ? "" : displayName.trim());
            redirectAttributes.addFlashAttribute("email", email == null ? "" : email.trim());
            return "redirect:/signup";
        }
    }

    @PostMapping("/logout")
    public String logout(HttpServletRequest request) {
        LoginSession.clear(request);
        return "redirect:/login";
    }
}
