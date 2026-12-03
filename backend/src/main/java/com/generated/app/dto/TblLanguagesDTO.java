package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblLanguages. Constraints come from the Access column metadata only. */
public class TblLanguagesDTO {
    private Long languageID;
    @NotNull(message = "LanguageName is required")
    @Size(max = 50, message = "LanguageName must be at most 50 characters")
    private String languageName;
    @Size(max = 50, message = "NativeName must be at most 50 characters")
    private String nativeName;

    public Long getLanguageID() { return languageID; }
    public void setLanguageID(Long languageID) { this.languageID = languageID; }

    public String getLanguageName() { return languageName; }
    public void setLanguageName(String languageName) { this.languageName = languageName; }

    public String getNativeName() { return nativeName; }
    public void setNativeName(String nativeName) { this.nativeName = nativeName; }

}