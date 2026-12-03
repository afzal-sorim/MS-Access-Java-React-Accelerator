package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblPersonLanguages. Constraints come from the Access column metadata only. */
public class TblPersonLanguagesDTO {
    private Long personLanguageID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    @NotNull(message = "LanguageID is required")
    private Long languageID;
    @Size(max = 20, message = "Fluency must be at most 20 characters")
    private String fluency;

    public Long getPersonLanguageID() { return personLanguageID; }
    public void setPersonLanguageID(Long personLanguageID) { this.personLanguageID = personLanguageID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public Long getLanguageID() { return languageID; }
    public void setLanguageID(Long languageID) { this.languageID = languageID; }

    public String getFluency() { return fluency; }
    public void setFluency(String fluency) { this.fluency = fluency; }

}