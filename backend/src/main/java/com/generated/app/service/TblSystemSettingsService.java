package com.generated.app.service;

import com.generated.app.entity.TblSystemSettings;
import com.generated.app.repository.TblSystemSettingsRepository;
import com.generated.app.dto.TblSystemSettingsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblSystemSettings operations.
 */
@Service
@Transactional
public class TblSystemSettingsService {

    @Autowired
    private TblSystemSettingsRepository tblSystemSettingsRepository;

    @Transactional(readOnly = true)
    public List<TblSystemSettings> findAll() {
        return tblSystemSettingsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblSystemSettings> findById(Long id) {
        return tblSystemSettingsRepository.findById(id);
    }

    public TblSystemSettings create(TblSystemSettingsDTO dto) {
        TblSystemSettings entity = new TblSystemSettings();
        entity.setSettingName(dto.getSettingName());
        entity.setSettingValue(dto.getSettingValue());
        entity.setDescription(dto.getDescription());
        return tblSystemSettingsRepository.save(entity);
    }

    public TblSystemSettings update(Long id, TblSystemSettingsDTO dto) {
        TblSystemSettings entity = tblSystemSettingsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblSystemSettings not found: " + id));
        entity.setSettingName(dto.getSettingName());
        entity.setSettingValue(dto.getSettingValue());
        entity.setDescription(dto.getDescription());
        return tblSystemSettingsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblSystemSettingsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblSystemSettings not found: " + id);
        }
        tblSystemSettingsRepository.deleteById(id);
    }
}
