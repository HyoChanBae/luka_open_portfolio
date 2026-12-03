package com.example.service;

import com.example.auth.PasswordHasher;
import com.example.auth.UserAccount;
import com.example.repository.UserRepository;
import org.springframework.stereotype.Service;

import java.util.Locale;
import java.util.regex.Pattern;

@Service
public class AuthService {
    private static final Pattern USER_ID_PATTERN = Pattern.compile("^[A-Za-z0-9_]{3,30}$");

    private final UserRepository userRepository;
    private final PasswordHasher passwordHasher = new PasswordHasher();

    public AuthService(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    public UserAccount login(String userId, String password) {
        String id = normalizeId(userId);
        if (id.isEmpty() || password == null || password.isEmpty()) {
            throw new IllegalArgumentException("아이디와 비밀번호를 입력해 주세요.");
        }
        UserAccount account = userRepository.findByUserId(id);
        if (account == null || !passwordHasher.matches(password, account.passwordHash())) {
            throw new IllegalArgumentException("아이디 또는 비밀번호가 올바르지 않습니다.");
        }
        if (account.status() != null && !"ACTIVE".equalsIgnoreCase(account.status())) {
            throw new IllegalArgumentException("사용할 수 없는 계정입니다.");
        }
        userRepository.touchLogin(account.userKey());
        return account;
    }

    public UserAccount signup(String userId, String password, String passwordConfirm, String displayName, String email) {
        String id = normalizeId(userId);
        if (!USER_ID_PATTERN.matcher(id).matches()) {
            throw new IllegalArgumentException("아이디는 영문, 숫자, 밑줄 3자 이상 30자 이하로 입력해 주세요.");
        }
        if (password == null || password.length() < 4 || password.length() > 50) {
            throw new IllegalArgumentException("비밀번호는 4자 이상 50자 이하로 입력해 주세요.");
        }
        if (!password.equals(passwordConfirm)) {
            throw new IllegalArgumentException("비밀번호 확인이 일치하지 않습니다.");
        }
        if (userRepository.findByUserId(id) != null) {
            throw new IllegalArgumentException("이미 사용 중인 아이디입니다.");
        }
        String name = displayName == null ? "" : displayName.trim();
        if (name.length() > 100) {
            throw new IllegalArgumentException("이름은 100자 이하로 입력해 주세요.");
        }
        String mail = email == null ? "" : email.trim();
        if (mail.length() > 255) {
            throw new IllegalArgumentException("이메일은 255자 이하로 입력해 주세요.");
        }
        userRepository.insert(
                id,
                passwordHasher.hash(password),
                name.isEmpty() ? id : name,
                mail.isEmpty() ? null : mail
        );
        return userRepository.findByUserId(id);
    }

    private String normalizeId(String userId) {
        return userId == null ? "" : userId.trim().toLowerCase(Locale.ROOT);
    }
}
