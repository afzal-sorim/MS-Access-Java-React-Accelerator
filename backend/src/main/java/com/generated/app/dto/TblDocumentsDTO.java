package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblDocuments. Constraints come from the Access column metadata only. */
public class TblDocumentsDTO {
    private Long documentID;
    private Long personID;
    @Size(max = 150, message = "DocumentName must be at most 150 characters")
    private String documentName;
    @Size(max = 50, message = "Category must be at most 50 characters")
    private String category;
    @Size(max = 255, message = "FilePath must be at most 255 characters")
    private String filePath;
    private LocalDateTime uploadDate;
    private LocalDateTime expiryDate;

    public Long getDocumentID() { return documentID; }
    public void setDocumentID(Long documentID) { this.documentID = documentID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public String getDocumentName() { return documentName; }
    public void setDocumentName(String documentName) { this.documentName = documentName; }

    public String getCategory() { return category; }
    public void setCategory(String category) { this.category = category; }

    public String getFilePath() { return filePath; }
    public void setFilePath(String filePath) { this.filePath = filePath; }

    public LocalDateTime getUploadDate() { return uploadDate; }
    public void setUploadDate(LocalDateTime uploadDate) { this.uploadDate = uploadDate; }

    public LocalDateTime getExpiryDate() { return expiryDate; }
    public void setExpiryDate(LocalDateTime expiryDate) { this.expiryDate = expiryDate; }

}