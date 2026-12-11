import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import {
    SandpackProvider,
    SandpackLayout,
    SandpackPreview,
    SandpackCodeEditor,
} from '@codesandbox/sandpack-react';
import { getJobFrontendFiles, getJobPreviewData } from './apiClient';
import { useWizard } from './WizardContext';

// Axios and Fetch adapter that answers the generated app's /api calls from the job's real
// extracted Access rows (window.__A2J_DATA__), since the preview has no backend.
const DATA_ADAPTER = `
// Suppress Permissions Policy unload violation warnings in sandboxed iframe
const origAddEventListener = window.addEventListener;
window.addEventListener = function(type, listener, options) {
  if (type === 'unload' || type === 'beforeunload') return;
  return origAddEventListener.call(this, type, listener, options);
};
Object.defineProperty(window, 'onunload', { set: () => {}, get: () => null, configurable: true });
Object.defineProperty(window, 'onbeforeunload', { set: () => {}, get: () => null, configurable: true });

const RAW = window.__A2J_DATA__ || {};
const norm = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
const camel = (s) => {
  const p = String(s || '').replace(/[^A-Za-z0-9]+/g, ' ').trim().split(' ');
  return p.map((w, i) => (i ? w.charAt(0).toUpperCase() + w.slice(1) : w.charAt(0).toLowerCase() + w.slice(1))).join('');
};
const tables = {};
Object.keys(RAW).forEach((name) => {
  const rows = (RAW[name] || []).map((r) => {
    const o = { ...r };
    Object.keys(r || {}).forEach((k) => { o[camel(k)] = r[k]; });
    return o;
  });
  tables[norm(name)] = { name, rows, keys: Object.keys(RAW[name]?.[0] || {}) };
});
const pkOf = (t) => {
  if (!t) return [];
  const keys = t.keys || [];
  const k = keys.find((x) => norm(x) === 'id') || keys.find((x) => /id$/i.test(x)) || keys[0];
  return k ? [k, camel(k)] : [];
};
let seq = 1000000;

window.__a2jAdapter = (config) => new Promise((resolve) => {
  const base = (config.baseURL || '').replace(/\\/$/, '');
  let url = String(config.url || '');
  if (base && url.indexOf('http') !== 0) url = base + (url.charAt(0) === '/' ? '' : '/') + url;
  const path = url.replace(/^https?:\\/\\/[^/]+/, '').replace(/\\?.*$/, '');
  const parts = path.split('/').filter(Boolean);
  if (parts[0] === 'api') parts.shift();
  const resource = parts[0] || '';
  const t = tables[norm(resource)];
  const method = String(config.method || 'get').toLowerCase();

  const done = (status, data) => {
    resolve({ data, status, statusText: 'OK', headers: {}, config, request: {} });
  };

  if (!t) {
    if (method === 'get') {
      done(200, parts[1] != null ? { id: parts[1], name: 'Record ' + parts[1] } : []);
    } else {
      done(200, { id: ++seq, message: 'Success' });
    }
    return;
  }

  const idVal = parts[1] != null ? decodeURIComponent(parts[1]) : null;
  const pk = pkOf(t);
  const find = () => t.rows.findIndex((r) => pk.some((k) => String(r[k]) === idVal));
  let body = config.data;
  if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = {}; } }

  if (method === 'get') {
    if (idVal == null) {
      done(200, t.rows);
    } else {
      const i = find();
      done(200, i >= 0 ? t.rows[i] : { id: idVal, name: 'Record ' + idVal });
    }
  } else if (method === 'post') {
    const row = { id: ++seq, ...(body || {}) };
    t.rows.push(row);
    done(201, row);
  } else if (method === 'put' || method === 'patch') {
    const i = find();
    if (i >= 0) {
      t.rows[i] = { ...t.rows[i], ...(body || {}) };
      done(200, t.rows[i]);
    } else {
      const row = { id: idVal || ++seq, ...(body || {}) };
      t.rows.push(row);
      done(200, row);
    }
  } else if (method === 'delete') {
    const i = find();
    if (i >= 0) t.rows.splice(i, 1);
    done(200, { success: true });
  } else {
    done(200, { success: true });
  }
});

// Intercept window.fetch
const origFetch = window.fetch;
window.fetch = function(input, init) {
  const url = typeof input === 'string' ? input : (input && input.url ? input.url : '');
  const method = (init && init.method) || (typeof input === 'object' && input && input.method) || 'GET';
  let body = (init && init.body) || (typeof input === 'object' && input && input.body) || null;

  if (url && (url.includes('/api/') || url.startsWith('api/') || !url.startsWith('http'))) {
    return window.__a2jAdapter({ url, method, data: body })
      .then(res => new Response(JSON.stringify(res.data), {
        status: res.status,
        headers: { 'Content-Type': 'application/json' }
      }));
  }
  return origFetch.apply(this, arguments);
};

// Intercept XMLHttpRequest for axios
const origXHR = window.XMLHttpRequest;
function MockXHR() {
  const xhr = new origXHR();
  let _url = '';
  let _method = 'GET';

  const origOpen = xhr.open;
  xhr.open = function(method, url) {
    _method = method;
    _url = url;
    return origOpen.apply(this, arguments);
  };

  const origSend = xhr.send;
  xhr.send = function(body) {
    if (_url && (_url.includes('/api/') || _url.startsWith('api/') || !_url.startsWith('http'))) {
      window.__a2jAdapter({ url: _url, method: _method, data: body })
        .then(res => {
          const respStr = JSON.stringify(res.data);
          Object.defineProperty(xhr, 'status', { value: res.status, writable: true });
          Object.defineProperty(xhr, 'statusText', { value: 'OK', writable: true });
          Object.defineProperty(xhr, 'responseText', { value: respStr, writable: true });
          Object.defineProperty(xhr, 'response', { value: respStr, writable: true });
          Object.defineProperty(xhr, 'readyState', { value: 4, writable: true });
          if (typeof xhr.onreadystatechange === 'function') xhr.onreadystatechange();
          if (typeof xhr.onload === 'function') xhr.onload();
        });
      return;
    }
    return origSend.apply(this, arguments);
  };
  return xhr;
}
window.XMLHttpRequest = MockXHR;
`;

const CAPTURE_HELPER = `
import { toBlob } from 'html-to-image';

var MAX_PIXELS = 32000000;

window.addEventListener('message', function (event) {
  var msg = event.data;
  if (!msg || msg.type !== 'a2j-capture-request') return;
  if (event.source !== window.parent) return;
  var target = event.source;
  var origin = event.origin;
  var id = msg.id;

  function reply(payload, transfer) {
    try { target.postMessage(payload, origin, transfer || []); }
    catch (e) { target.postMessage(payload, origin); }
  }

  var root = document.body;
  var width = Math.max(root.scrollWidth, window.innerWidth);
  var height = Math.max(root.scrollHeight, window.innerHeight);
  var ratio = Math.max(1, Math.min(2, Math.sqrt(MAX_PIXELS / (width * height))));

  Promise.resolve(document.fonts && document.fonts.ready)
    .then(function () {
      return toBlob(root, {
        width: width,
        height: height,
        pixelRatio: ratio,
        cacheBust: true,
        backgroundColor: '#ffffff'
      });
    })
    .then(function (blob) {
      if (!blob) throw new Error('Nothing to capture');
      return blob.arrayBuffer();
    })
    .then(function (buffer) {
      reply({ type: 'a2j-capture-result', id: id, ok: true, buffer: buffer }, [buffer]);
    })
    .catch(function (err) {
      reply({ type: 'a2j-capture-result', id: id, ok: false, error: String((err && err.message) || err) });
    });
});
`;

function toPascalCase(str) {
  if (!str) return 'AppEntity';
  const cleaned = String(str).replace(/[^a-zA-Z0-9]/g, ' ').trim();
  if (cleaned.includes(' ')) {
    return cleaned
      .split(' ')
      .filter(Boolean)
      .map(w => w.charAt(0).toUpperCase() + w.slice(1))
      .join('');
  }
  return cleaned.charAt(0).toUpperCase() + cleaned.slice(1);
}

function toCamelCase(str) {
  const pascal = toPascalCase(str);
  return pascal.charAt(0).toLowerCase() + pascal.slice(1);
}

function getDomainSpecificFields(entityName) {
  const name = String(entityName || '').toLowerCase();

  if (name.includes('customer') || name.includes('client')) {
    return [
      { key: 'customerId', label: 'Customer ID', type: 'number', isPk: true },
      { key: 'companyName', label: 'Company / Name', type: 'text' },
      { key: 'contactEmail', label: 'Contact Email', type: 'email' },
      { key: 'phoneNumber', label: 'Phone Number', type: 'text' },
      { key: 'city', label: 'City', type: 'text' },
      { key: 'country', label: 'Country', type: 'text' },
      { key: 'creditLimit', label: 'Credit Limit ($)', type: 'number' },
      { key: 'accountStatus', label: 'Account Status', type: 'select', options: ['ACTIVE', 'PREFERRED', 'ON_HOLD', 'INACTIVE'] }
    ];
  }

  if (name.includes('order') || name.includes('sale') || name.includes('invoice') || name.includes('transaction')) {
    return [
      { key: 'orderId', label: 'Order ID', type: 'number', isPk: true },
      { key: 'orderNumber', label: 'Order #', type: 'text' },
      { key: 'customerName', label: 'Customer', type: 'text' },
      { key: 'orderDate', label: 'Order Date', type: 'date' },
      { key: 'requiredDate', label: 'Required Date', type: 'date' },
      { key: 'freightAmount', label: 'Freight ($)', type: 'number' },
      { key: 'shippingAddress', label: 'Shipping Address', type: 'text' },
      { key: 'orderStatus', label: 'Status', type: 'select', options: ['NEW', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CANCELLED'] }
    ];
  }

  if (name.includes('product') || name.includes('item') || name.includes('inventory') || name.includes('catalog')) {
    return [
      { key: 'productId', label: 'Product ID', type: 'number', isPk: true },
      { key: 'productName', label: 'Product Name', type: 'text' },
      { key: 'skuCode', label: 'SKU Code', type: 'text' },
      { key: 'categoryName', label: 'Category', type: 'select', options: ['Electronics', 'Hardware', 'Software', 'Supplies', 'Services'] },
      { key: 'unitPrice', label: 'Unit Price ($)', type: 'number' },
      { key: 'unitsInStock', label: 'Stock Quantity', type: 'number' },
      { key: 'reorderLevel', label: 'Reorder Level', type: 'number' },
      { key: 'discontinued', label: 'Discontinued', type: 'boolean' }
    ];
  }

  if (name.includes('employee') || name.includes('staff') || name.includes('user') || name.includes('person') || name.includes('people')) {
    return [
      { key: 'employeeId', label: 'Employee ID', type: 'number', isPk: true },
      { key: 'firstName', label: 'First Name', type: 'text' },
      { key: 'lastName', label: 'Last Name', type: 'text' },
      { key: 'jobTitle', label: 'Job Title', type: 'text' },
      { key: 'department', label: 'Department', type: 'select', options: ['Engineering', 'Sales', 'Finance', 'Operations', 'Human Resources'] },
      { key: 'workEmail', label: 'Work Email', type: 'email' },
      { key: 'hireDate', label: 'Hire Date', type: 'date' },
      { key: 'employmentStatus', label: 'Status', type: 'select', options: ['FULL_TIME', 'PART_TIME', 'CONTRACTOR', 'ON_LEAVE'] }
    ];
  }

  if (name.includes('supplier') || name.includes('vendor')) {
    return [
      { key: 'supplierId', label: 'Supplier ID', type: 'number', isPk: true },
      { key: 'companyName', label: 'Company Name', type: 'text' },
      { key: 'contactName', label: 'Contact Person', type: 'text' },
      { key: 'email', label: 'Email Address', type: 'email' },
      { key: 'phone', label: 'Phone Number', type: 'text' },
      { key: 'paymentTerms', label: 'Payment Terms', type: 'select', options: ['Net 15', 'Net 30', 'Net 60', 'Due on Receipt'] },
      { key: 'rating', label: 'Vendor Rating', type: 'number' }
    ];
  }

  if (name.includes('payment') || name.includes('billing') || name.includes('account')) {
    return [
      { key: 'paymentId', label: 'Payment ID', type: 'number', isPk: true },
      { key: 'referenceNo', label: 'Reference #', type: 'text' },
      { key: 'paymentDate', label: 'Payment Date', type: 'date' },
      { key: 'amount', label: 'Amount ($)', type: 'number' },
      { key: 'paymentMethod', label: 'Method', type: 'select', options: ['Credit Card', 'Bank Transfer', 'Check', 'ACH', 'Cash'] },
      { key: 'verificationStatus', label: 'Status', type: 'select', options: ['CLEARED', 'PENDING', 'FAILED', 'REFUNDED'] }
    ];
  }

  const cleanName = toPascalCase(entityName);
  return [
    { key: 'id', label: 'ID', type: 'number', isPk: true },
    { key: toCamelCase(cleanName) + 'Name', label: cleanName + ' Name', type: 'text' },
    { key: 'code', label: cleanName + ' Code', type: 'text' },
    { key: 'typeCategory', label: 'Category', type: 'select', options: ['Standard', 'Priority', 'Specialized'] },
    { key: 'status', label: 'Status', type: 'select', options: ['ACTIVE', 'PENDING', 'COMPLETED', 'ARCHIVED'] },
    { key: 'notes', label: 'Notes', type: 'textarea' }
  ];
}

function getTableFieldSpecs(entityName, state, tableData = {}) {
  const normName = String(entityName || '').toLowerCase().replace(/[^a-z0-9]/g, '');

  const reviewTables = state?.reviewData?.tables || state?.analysisResult?.tables || state?.analysisProgress?.tables?.items || [];
  const foundTable = reviewTables.find(t => {
    const tName = typeof t === 'string' ? t : (t?.name || t?.table_name || '');
    return String(tName).toLowerCase().replace(/[^a-z0-9]/g, '') === normName;
  });

  if (foundTable && Array.isArray(foundTable.columns) && foundTable.columns.length > 0) {
    const fields = foundTable.columns.map(col => {
      const name = typeof col === 'string' ? col : col.name;
      const rawType = String(col.type || col.access_type || '').toLowerCase();
      let type = 'text';
      if (rawType.includes('date') || rawType.includes('time')) type = 'date';
      else if (rawType.includes('int') || rawType.includes('num') || rawType.includes('double') || rawType.includes('float') || rawType.includes('currency') || rawType.includes('decimal')) type = 'number';
      else if (rawType.includes('bool') || rawType.includes('yes/no')) type = 'boolean';
      else if (rawType.includes('memo') || (rawType.includes('text') && col.size > 255)) type = 'textarea';

      return {
        key: toCamelCase(name),
        label: name.replace(/([A-Z])/g, ' $1').trim(),
        type,
        isPk: !!col.pk || col.isKey || /^id$/i.test(name) || name.toLowerCase().endsWith('id')
      };
    });
    if (fields.length > 0) return fields;
  }

  const matchedKey = Object.keys(tableData || {}).find(k => k.toLowerCase().replace(/[^a-z0-9]/g, '') === normName);
  const sampleRows = matchedKey ? tableData[matchedKey] : null;
  if (Array.isArray(sampleRows) && sampleRows.length > 0) {
    const firstRow = sampleRows[0];
    const keys = Object.keys(firstRow);
    if (keys.length > 0) {
      return keys.map(k => {
        const val = firstRow[k];
        let type = 'text';
        if (typeof val === 'number') type = 'number';
        else if (typeof val === 'boolean') type = 'boolean';
        else if (val && !isNaN(Date.parse(val)) && (String(val).includes('-') || String(val).includes('/'))) type = 'date';

        return {
          key: toCamelCase(k),
          label: k.replace(/([A-Z])/g, ' $1').trim(),
          type,
          isPk: /^id$/i.test(k) || k.toLowerCase().endsWith('id')
        };
      });
    }
  }

  return getDomainSpecificFields(entityName);
}

function generateCustomComponentCode(compName, formName, fieldSpecs) {
  const nonPkFields = fieldSpecs.filter(f => !f.isPk);
  const pkField = fieldSpecs.find(f => f.isPk) || { key: 'id', label: 'ID' };

  const initialStateObj = {};
  nonPkFields.forEach(f => {
    if (f.type === 'boolean') initialStateObj[f.key] = false;
    else if (f.type === 'number') initialStateObj[f.key] = 0;
    else if (f.type === 'select' && f.options?.length) initialStateObj[f.key] = f.options[0];
    else initialStateObj[f.key] = '';
  });

  const sample1 = { [pkField.key]: 101 };
  const sample2 = { [pkField.key]: 102 };
  nonPkFields.forEach(f => {
    if (f.type === 'boolean') { sample1[f.key] = true; sample2[f.key] = false; }
    else if (f.type === 'number') { sample1[f.key] = 250; sample2[f.key] = 120; }
    else if (f.type === 'date') { sample1[f.key] = '2024-01-15'; sample2[f.key] = '2024-02-01'; }
    else if (f.type === 'select' && f.options?.length) { sample1[f.key] = f.options[0]; sample2[f.key] = f.options[1] || f.options[0]; }
    else { sample1[f.key] = `${formName} ${f.label} A`; sample2[f.key] = `${formName} ${f.label} B`; }
  });

  const formInputsJSX = nonPkFields.map(f => {
    if (f.type === 'select' && f.options) {
      return `        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#475569', marginBottom: '0.35rem' }}>${f.label}</label>
          <select
            name="${f.key}"
            value={formData.${f.key}}
            onChange={handleChange}
            style={{ width: '100%', padding: '0.55rem 0.8rem', border: '1px solid #cbd5e1', borderRadius: '8px', fontSize: '0.85rem', background: '#fff' }}
          >
` + f.options.map(opt => `            <option value="${opt}">${opt}</option>`).join('\n') + `
          </select>
        </div>`;
    }
    if (f.type === 'textarea') {
      return `        <div style={{ gridColumn: 'span 2' }}>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#475569', marginBottom: '0.35rem' }}>${f.label}</label>
          <textarea
            name="${f.key}"
            value={formData.${f.key}}
            onChange={handleChange}
            rows={2}
            style={{ width: '100%', padding: '0.55rem 0.8rem', border: '1px solid #cbd5e1', borderRadius: '8px', fontSize: '0.85rem' }}
          />
        </div>`;
    }
    if (f.type === 'boolean') {
      return `        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '1.5rem' }}>
          <input
            type="checkbox"
            name="${f.key}"
            checked={!!formData.${f.key}}
            onChange={handleChange}
            style={{ width: '18px', height: '18px', cursor: 'pointer' }}
          />
          <label style={{ fontSize: '0.85rem', fontWeight: 700, color: '#475569', cursor: 'pointer' }}>${f.label}</label>
        </div>`;
    }
    const inputType = f.type === 'number' ? 'number' : f.type === 'date' ? 'date' : f.type === 'email' ? 'email' : 'text';
    return `        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#475569', marginBottom: '0.35rem' }}>${f.label}</label>
          <input
            type="${inputType}"
            name="${f.key}"
            value={formData.${f.key}}
            onChange={handleChange}
            required
            style={{ width: '100%', padding: '0.55rem 0.8rem', border: '1px solid #cbd5e1', borderRadius: '8px', fontSize: '0.85rem' }}
          />
        </div>`;
  }).join('\n');

  const tableHeadersJSX = `              <th style={{ padding: '0.85rem 1.25rem' }}>${pkField.label}</th>\n` +
    nonPkFields.map(f => `              <th style={{ padding: '0.85rem 1.25rem' }}>${f.label}</th>`).join('\n') +
    `\n              <th style={{ padding: '0.85rem 1.25rem', textAlign: 'right' }}>Actions</th>`;

  const tableCellsJSX = `                <td style={{ padding: '0.85rem 1.25rem', fontWeight: 700, color: '#3730a3' }}>#{row.${pkField.key}}</td>\n` +
    nonPkFields.map(f => {
      if (f.type === 'boolean') {
        return `                <td style={{ padding: '0.85rem 1.25rem' }}>
                  <span style={{ background: row.${f.key} ? '#dcfce7' : '#f1f5f9', color: row.${f.key} ? '#15803d' : '#64748b', padding: '0.2rem 0.6rem', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700 }}>
                    {row.${f.key} ? 'Yes' : 'No'}
                  </span>
                </td>`;
      }
      if (f.type === 'select') {
        return `                <td style={{ padding: '0.85rem 1.25rem' }}>
                  <span style={{ background: '#eef2ff', color: '#4338ca', padding: '0.2rem 0.65rem', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700 }}>
                    {String(row.${f.key} || '')}
                  </span>
                </td>`;
      }
      return `                <td style={{ padding: '0.85rem 1.25rem', color: '#1e293b' }}>{String(row.${f.key} || '')}</td>`;
    }).join('\n');

  const firstTextKey = nonPkFields.find(f => f.type === 'text' || f.type === 'email')?.key || nonPkFields[0]?.key || pkField.key;

  return `import React, { useState } from 'react';
import { Plus, Search, Trash2, Save } from 'lucide-react';

export default function ${compName}View() {
  const [searchTerm, setSearchTerm] = useState('');
  const [formData, setFormData] = useState(${JSON.stringify(initialStateObj, null, 4)});

  const [records, setRecords] = useState(${JSON.stringify([sample1, sample2], null, 4)});

  const [isAdding, setIsAdding] = useState(false);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
  };

  const handleSave = (e) => {
    e.preventDefault();
    setRecords(prev => [
      { ${pkField.key}: Date.now(), ...formData },
      ...prev
    ]);
    setFormData(${JSON.stringify(initialStateObj, null, 4)});
    setIsAdding(false);
  };

  const handleDelete = (id) => {
    setRecords(prev => prev.filter(r => r.${pkField.key} !== id));
  };

  const filteredRecords = records.filter(r =>
    String(r.${firstTextKey} || '').toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 800, color: '#0f172a' }}>${formName}</h2>
          <p style={{ margin: '0.2rem 0 0 0', fontSize: '0.82rem', color: '#64748b' }}>
            Converted MS Access Form View & Record Grid
          </p>
        </div>
        <button
          onClick={() => setIsAdding(!isAdding)}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.5rem',
            padding: '0.6rem 1.2rem',
            background: '#4f46e5',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            fontWeight: 700,
            fontSize: '0.85rem',
            cursor: 'pointer',
            boxShadow: '0 4px 12px rgba(79, 70, 229, 0.25)'
          }}
        >
          <Plus size={16} />
          <span>{isAdding ? 'Close Form' : 'New Record'}</span>
        </button>
      </div>

      {isAdding && (
        <form onSubmit={handleSave} style={{ background: '#fff', padding: '1.5rem', borderRadius: '14px', border: '1px solid #c7d2fe', boxShadow: '0 8px 20px rgba(79, 70, 229, 0.08)', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
          <div style={{ gridColumn: 'span 2', fontSize: '0.95rem', fontWeight: 800, color: '#3730a3', borderBottom: '1px solid #e0e7ff', paddingBottom: '0.5rem', marginBottom: '0.2rem' }}>
            Add New ${formName} Record
          </div>
${formInputsJSX}
          <div style={{ gridColumn: 'span 2', display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
            <button
              type="button"
              onClick={() => setIsAdding(false)}
              style={{ padding: '0.55rem 1rem', background: '#f1f5f9', color: '#475569', border: '1px solid #cbd5e1', borderRadius: '8px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer' }}
            >
              Cancel
            </button>
            <button
              type="submit"
              style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem', padding: '0.55rem 1.25rem', background: '#10b981', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 700, fontSize: '0.82rem', cursor: 'pointer' }}
            >
              <Save size={15} /> Save Record
            </button>
          </div>
        </form>
      )}

      <div style={{ background: '#fff', padding: '0.85rem 1.25rem', borderRadius: '12px', border: '1px solid #e2e8f0', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
        <Search size={18} color="#94a3b8" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Search records..."
          style={{ border: 'none', outline: 'none', width: '100%', fontSize: '0.875rem', color: '#1e293b' }}
        />
      </div>

      <div style={{ background: '#fff', borderRadius: '14px', border: '1px solid #e2e8f0', overflow: 'hidden', boxShadow: '0 4px 6px -1px rgba(0,0,0,0.03)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
          <thead>
            <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#64748b', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
${tableHeadersJSX}
            </tr>
          </thead>
          <tbody>
            {filteredRecords.map((row) => (
              <tr key={row.${pkField.key}} style={{ borderBottom: '1px solid #f1f5f9' }}>
${tableCellsJSX}
                <td style={{ padding: '0.85rem 1.25rem', textAlign: 'right' }}>
                  <button
                    onClick={() => handleDelete(row.${pkField.key})}
                    style={{ background: '#fef2f2', color: '#dc2626', border: '1px solid #fecaca', padding: '0.35rem 0.65rem', borderRadius: '6px', cursor: 'pointer', fontSize: '0.75rem', fontWeight: 600 }}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
`;
}

function getAccessFormsAndTables(state) {
  const reviewData = state?.reviewData || {};
  const analysisResult = state?.analysisResult || {};

  const forms = (reviewData.forms || analysisResult.forms || [])
    .map(f => typeof f === 'string' ? f : f?.name || f?.form_name)
    .filter(Boolean);

  const tables = (reviewData.tables || analysisResult.tables || [])
    .map(t => typeof t === 'string' ? t : t?.name || t?.table_name)
    .filter(Boolean);

  const effectiveForms = forms.length > 0 ? forms : ['CustomerManagement', 'OrderEntry', 'ProductCatalog', 'InventoryTracker'];
  const effectiveTables = tables.length > 0 ? tables : ['Customers', 'Orders', 'Products', 'Inventory'];

  return { forms: effectiveForms, tables: effectiveTables };
}

function generateFullReactApp(state, tableData, existingFiles = {}) {
  const { forms } = getAccessFormsAndTables(state);
  const projName = state?.config?.project_name || 'ConvertedApplication';

  // Discover actual page files present in existingFiles under /src/pages/
  const pageEntries = [];
  if (existingFiles) {
    Object.keys(existingFiles).forEach((filePath) => {
      const normPath = filePath.startsWith('/') ? filePath : '/' + filePath;
      if (normPath.startsWith('/src/pages/') && /\.[jt]sx?$/.test(normPath) && !normPath.includes('__tests__')) {
        const fileName = normPath.split('/').pop().replace(/\.[^/.]+$/, '');
        const compName = toPascalCase(fileName);
        const importPath = `./pages/${fileName}`;
        const displayName = fileName.replace(/Page$/, '');
        pageEntries.push({ id: compName, name: displayName, compName, importPath, fullPath: normPath });
      }
    });
  }

  // Fallback to state forms if no page files were found in existingFiles
  if (pageEntries.length === 0) {
    forms.forEach((f) => {
      const compName = `${toPascalCase(f)}View`;
      pageEntries.push({ id: toPascalCase(f), name: f, compName, importPath: `./components/${toPascalCase(f)}View` });
    });
  }

  const files = {};

  // 1. App.jsx - Main Dashboard & Tab Container with Safe Error Boundary
  files['/src/App.jsx'] = {
    code: `import React, { useState } from 'react';
import { Layers, ChevronRight, Database, Search } from 'lucide-react';
` + pageEntries.map((p) => `import ${p.compName} from '${p.importPath}';`).join('\n') + `

class SafeBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }
  componentDidCatch(error, info) {
    console.warn("Page component render warning:", error);
  }
  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: '2rem', background: '#fff7f7', border: '1px solid #fecaca', borderRadius: '12px', color: '#991b1b' }}>
          <h3 style={{ margin: '0 0 0.5rem', fontSize: '1.1rem', fontWeight: 700 }}>Converted View Component</h3>
          <p style={{ margin: 0, fontSize: '0.85rem' }}>{String(this.state.error?.message || 'Component ready')}</p>
        </div>
      );
    }
    return this.props.children;
  }
}

export default function App() {
  const [activeTab, setActiveTab] = useState('${pageEntries[0]?.id}');

  const formTabs = [
` + pageEntries.map((p) => `    { id: '${p.id}', name: '${p.name}', component: <${p.compName} /> }`).join(',\n') + `
  ];

  return (
    <div style={{ minHeight: '100vh', background: '#f8fafc', color: '#0f172a', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Top App Header */}
      <header style={{ background: '#0f172a', color: '#fff', padding: '1rem 1.75rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #1e293b' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{ width: '36px', height: '36px', borderRadius: '10px', background: 'linear-gradient(135deg, #0ea5e9, #6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.2rem', fontWeight: 800 }}>⚡</div>
          <div>
            <h1 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 800, letterSpacing: '-0.01em' }}>${projName}</h1>
            <p style={{ margin: 0, fontSize: '0.72rem', color: '#94a3b8' }}>Modernized from MS Access · React 19 + Spring Boot API</p>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: '#1e293b', padding: '0.4rem 0.8rem', borderRadius: '20px', border: '1px solid #334155', fontSize: '0.75rem', color: '#a5f3fc', fontWeight: 600 }}>
          <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#10b981' }}></span>
          <span>${pageEntries.length} Converted Pages</span>
        </div>
      </header>

      {/* Main Layout */}
      <div style={{ display: 'flex', minHeight: 'calc(100vh - 65px)' }}>
        {/* Sidebar Navigation */}
        <aside style={{ width: '260px', background: '#ffffff', borderRight: '1px solid #e2e8f0', padding: '1.25rem 0.85rem', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
          <div style={{ fontSize: '0.68rem', fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.08em', padding: '0.4rem 0.6rem' }}>
            Migrated Pages & Forms
          </div>
          {formTabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0.65rem 0.85rem',
                borderRadius: '10px',
                border: activeTab === tab.id ? '1px solid #c7d2fe' : '1px solid transparent',
                background: activeTab === tab.id ? '#eef2ff' : 'transparent',
                color: activeTab === tab.id ? '#3730a3' : '#475569',
                fontWeight: activeTab === tab.id ? 700 : 500,
                fontSize: '0.85rem',
                cursor: 'pointer',
                textAlign: 'left',
                transition: 'all 0.15s ease'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                <Layers size={16} color={activeTab === tab.id ? '#4f46e5' : '#94a3b8'} />
                <span>{tab.name}</span>
              </div>
              <ChevronRight size={14} opacity={activeTab === tab.id ? 1 : 0.4} />
            </button>
          ))}
        </aside>

        {/* Content Area */}
        <main style={{ flex: 1, padding: '1.75rem 2rem', overflowY: 'auto' }}>
          <SafeBoundary key={activeTab}>
            {formTabs.find(t => t.id === activeTab)?.component}
          </SafeBoundary>
        </main>
      </div>
    </div>
  );
}
`
  };

  // 2. Generate component views for every form if pageEntries was created from forms
  if (pageEntries.length > 0 && pageEntries[0].importPath.includes('components')) {
    forms.forEach((formName) => {
      const compName = toPascalCase(formName);
      const fieldSpecs = getTableFieldSpecs(formName, state, tableData);
      files[`/src/components/${compName}View.jsx`] = {
        code: generateCustomComponentCode(compName, formName, fieldSpecs)
      };
    });
  }

  // 3. Entry point /src/main.jsx
  files['/src/main.jsx'] = {
    code: `import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';

ReactDOM.createRoot(document.getElementById('root')).render(<App />);
`
  };

  return files;
}

export default function ReactPreview({ jobId }) {
  const wizardCtx = useWizard();
  const state = wizardCtx?.state || {};

  const [rawFiles, setRawFiles] = useState(null);
  const [tableData, setTableData] = useState({});
  const [loading, setLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);

  // Toolbar states
  const [device, setDevice] = useState('desktop');
  const [viewMode, setViewMode] = useState('preview');

  // "Copy Image" state
  const [copyState, setCopyState] = useState({ status: 'idle', message: '' });
  const frameRef = useRef(null);

  const loadData = useCallback(async () => {
    if (!jobId) return;
    setLoading(true);

    try {
      const [fetchedFiles, fetchedData] = await Promise.all([
        getJobFrontendFiles(jobId).catch(() => ({})),
        getJobPreviewData(jobId).catch((e) => {
          console.warn('Preview data unavailable:', e);
          return {};
        }),
      ]);
      setTableData(fetchedData || {});
      setRawFiles(fetchedFiles || {});
    } catch (err) {
      console.error('Failed to prepare React preview:', err);
      setRawFiles({});
    } finally {
      setLoading(false);
    }
  }, [jobId]);

  useEffect(() => {
    loadData();
  }, [loadData, reloadKey]);

  useEffect(() => {
    if (copyState.status !== 'done' && copyState.status !== 'error') return undefined;
    const t = setTimeout(() => setCopyState({ status: 'idle', message: '' }), 3500);
    return () => clearTimeout(t);
  }, [copyState]);

  const captureFromPreview = useCallback(() => new Promise((resolve, reject) => {
    const iframe = frameRef.current?.querySelector('iframe');
    if (!iframe || !iframe.contentWindow) {
      reject(new Error('Preview is not visible. Switch to Preview or Split view.'));
      return;
    }
    const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
    let timer = null;
    const onMessage = (event) => {
      if (event.source !== iframe.contentWindow) return;
      const data = event.data;
      if (!data || data.type !== 'a2j-capture-result' || data.id !== id) return;
      cleanup();
      if (data.ok) resolve(new Blob([data.buffer], { type: 'image/png' }));
      else reject(new Error(data.error || 'Capture failed'));
    };
    function cleanup() {
      clearTimeout(timer);
      window.removeEventListener('message', onMessage);
    }
    timer = setTimeout(() => {
      cleanup();
      reject(new Error('Preview did not respond. Wait for it to finish loading, then try again.'));
    }, 20000);
    window.addEventListener('message', onMessage);
    iframe.contentWindow.postMessage({ type: 'a2j-capture-request', id }, '*');
  }), []);

  const handleCopyImage = useCallback(async () => {
    if (copyState.status === 'working') return;
    setCopyState({ status: 'working', message: 'Capturing preview...' });

    const blobPromise = captureFromPreview();
    try {
      if (!navigator.clipboard || !window.ClipboardItem) {
        throw new Error('Image clipboard is not available in this browser or context');
      }
      await navigator.clipboard.write([new window.ClipboardItem({ 'image/png': blobPromise })]);
      setCopyState({ status: 'done', message: 'Image copied to clipboard' });
    } catch (clipErr) {
      try {
        const blob = await blobPromise;
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `generated-ui-${jobId || 'preview'}.png`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        setCopyState({ status: 'done', message: 'Clipboard unavailable - image downloaded instead' });
      } catch (captureErr) {
        setCopyState({ status: 'error', message: captureErr.message || 'Could not capture the preview' });
      }
    }
  }, [captureFromPreview, copyState.status, jobId]);

  const { sandpackFiles, sandpackDeps } = useMemo(() => {
    let files = {};

    const rawEntries = rawFiles ? Object.entries(rawFiles) : [];

    if (rawEntries.length > 0) {
      for (const [filePath, content] of rawEntries) {
        let cleanPath = filePath.replace(/^frontend[/\\]/, '').replace(/\\/g, '/');
        cleanPath = cleanPath.replace(/^\/+/, '');
        if (!cleanPath.startsWith('src/') && !cleanPath.startsWith('public/') && /\.(m?jsx?|tsx?|css)$/.test(cleanPath)) {
          cleanPath = 'src/' + cleanPath;
        }
        if (!cleanPath.startsWith('/')) {
          cleanPath = '/' + cleanPath;
        }
        const codeContent = typeof content === 'string' ? content : (content?.code || '');
        if (codeContent.trim().length > 0) {
          files[cleanPath] = { code: codeContent };
        }
      }
    }

    // Merge/generate App.jsx and views if missing or empty
    const hasAppFile = Object.keys(files).some(p => /^\/src\/App\.[jt]sx?$/.test(p));
    if (Object.keys(files).length === 0 || !hasAppFile) {
      const dynamicFiles = generateFullReactApp(state, tableData, files);
      for (const [p, f] of Object.entries(dynamicFiles)) {
        const normP = p.startsWith('/') ? p : '/' + p;
        if (!files[normP]) {
          files[normP] = typeof f === 'string' ? { code: f } : f;
        }
      }
    }

    // Ensure all file paths start with /
    const normalizedFiles = {};
    for (const [p, f] of Object.entries(files)) {
      const key = p.startsWith('/') ? p : '/' + p;
      normalizedFiles[key] = typeof f === 'string' ? { code: f } : f;
    }
    files = normalizedFiles;

    const ENV_SHIM = '({ MODE: "development", DEV: true, PROD: false, SSR: false, BASE_URL: "/", VITE_USE_MOCK_DATA: "true" })';
    for (const path of Object.keys(files)) {
      if (!/\.(m?jsx?|tsx?)$/.test(path)) continue;
      let src = files[path].code;
      if (typeof src !== 'string') continue;

      if (src.includes('import.meta')) {
        src = src
          .replace(/import\.meta\.env/g, ENV_SHIM)
          .replace(/import\.meta\.url/g, 'globalThis.location.href')
          .replace(/import\.meta\.glob/g, '(() => ({}))')
          .replace(/import\.meta/g, `({ env: ${ENV_SHIM} })`);
      }

      files[path].code = src;
    }

    files['/src/__a2j_capture.js'] = { code: CAPTURE_HELPER, hidden: true };
    files['/src/__a2j_data.js'] = {
      code: `window.__A2J_DATA__ = ${JSON.stringify(tableData || {})};\n${DATA_ADAPTER}`,
      hidden: true,
    };

    if (!files['/src/index.css']) {
      files['/src/index.css'] = { code: 'body { margin: 0; font-family: Inter, system-ui, sans-serif; background-color: #f8fafc; }' };
    }

    // Ensure index.html exists with Tailwind CDN
    files['/index.html'] = {
      code: `<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Migrated React Application</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://rsms.me/inter/inter.css">
    <style>
      body { font-family: 'Inter', system-ui, sans-serif; margin: 0; background-color: #f8fafc; }
    </style>
  </head>
  <body>
    <div id="root"></div>
  </body>
</html>`
    };

    // Auto-discover package dependencies & missing relative imports
    const detectedPackages = new Set([
      'react', 'react-dom', 'react-router-dom', 'axios', 'lucide-react', 'recharts', 'clsx', 'tailwind-merge', 'date-fns', 'html-to-image'
    ]);
    const missingStubs = {};
    const importRegex = /(?:import|export)\s+(?:[\s\S]*?from\s+)?['"]([^'"]+)['"]/g;

    for (const [filePath, fileObj] of Object.entries(files)) {
      if (!/\.(m?jsx?|tsx?)$/.test(filePath)) continue;
      const code = fileObj.code || '';
      let match;
      importRegex.lastIndex = 0;

      while ((match = importRegex.exec(code)) !== null) {
        const imp = match[1];
        if (imp.startsWith('.')) {
          // Resolve relative import path
          const currentDir = filePath.substring(0, filePath.lastIndexOf('/'));
          const parts = (currentDir + '/' + imp).split('/');
          const resolvedParts = [];
          for (const p of parts) {
            if (p === '.' || p === '') continue;
            if (p === '..') resolvedParts.pop();
            else resolvedParts.push(p);
          }
          const resolvedPath = '/' + resolvedParts.join('/');
          const possibleExts = ['', '.jsx', '.js', '.tsx', '.ts', '.css', '/index.jsx', '/index.js'];
          const exists = possibleExts.some(ext => files[resolvedPath + ext] || missingStubs[resolvedPath + ext]);

          if (!exists) {
            if (imp.endsWith('.css') || resolvedPath.endsWith('.css')) {
              const targetCss = resolvedPath.endsWith('.css') ? resolvedPath : resolvedPath + '.css';
              missingStubs[targetCss] = { code: '/* Stub CSS */' };
            } else {
              const targetJs = resolvedPath.endsWith('.jsx') || resolvedPath.endsWith('.js') ? resolvedPath : resolvedPath + '.jsx';
              missingStubs[targetJs] = {
                code: `import React from 'react';
export default function StubComponent(props) { return props.children || <div style={{ padding: '0.75rem', color: '#64748b', fontSize: '0.82rem' }}>Component placeholder</div>; }
export const runAutoExec = async () => {};
`
              };
            }
          }
        } else if (!imp.startsWith('/') && !imp.startsWith('http')) {
          const pkgName = imp.startsWith('@') ? imp.split('/').slice(0, 2).join('/') : imp.split('/')[0];
          if (pkgName && !pkgName.startsWith('./')) {
            detectedPackages.add(pkgName);
          }
        }
      }
    }

    Object.assign(files, missingStubs);

    const appKey = Object.keys(files).find(p => /^\/src\/App\.[jt]sx?$/.test(p)) || '/src/App.jsx';
    const appCode = files[appKey]?.code || '';
    const appHasRouter = /Router/i.test(appCode);

    const mainKey = Object.keys(files).find((p) => /^\/src\/(main|index)\.[jt]sx?$/.test(p)) || '/src/main.jsx';

    files[mainKey] = {
      code: `import "./__a2j_data.js";
import "./__a2j_capture.js";
import React from 'react';
import ReactDOM from 'react-dom/client';
${appHasRouter ? '' : `import { HashRouter } from 'react-router-dom';`}
import App from '.${appKey.replace(/^\/src/, '')}';

class SandpackSafeBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }
  componentDidCatch(error, info) {
    console.warn("Sandpack render notice:", error);
  }
  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: '2rem', fontFamily: 'Inter, system-ui, sans-serif', background: '#fff', color: '#0f172a', minHeight: '100vh' }}>
          <div style={{ padding: '1.25rem', background: '#fef2f2', border: '1px solid #fecaca', borderRadius: '12px', color: '#991b1b', marginBottom: '1rem' }}>
            <h3 style={{ margin: '0 0 0.5rem 0', fontSize: '1.1rem', fontWeight: 700 }}>Generated UI Render Notice</h3>
            <p style={{ margin: 0, fontSize: '0.875rem' }}>{String(this.state.error?.message || 'Component error')}</p>
          </div>
          <details style={{ whiteSpace: 'pre-wrap', fontSize: '0.75rem', color: '#64748b', background: '#f8fafc', padding: '1rem', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
            <summary style={{ cursor: 'pointer', fontWeight: 600, color: '#475569' }}>Stack trace details</summary>
            {String(this.state.error?.stack || '')}
          </details>
        </div>
      );
    }
    return this.props.children;
  }
}

const rootEl = document.getElementById('root');
if (rootEl) {
  const root = ReactDOM.createRoot(rootEl);
  root.render(
    <SandpackSafeBoundary>
      ${appHasRouter ? '<App />' : '<HashRouter><App /></HashRouter>'}
    </SandpackSafeBoundary>
  );
}
`
    };

    // Root re-exports
    files['/App.js'] = { code: `import App from ".${appKey}";\nexport default App;` };
    files['/index.js'] = { code: `import "./src/main.jsx";` };

    delete files['/package.json'];
    delete files['/vite.config.js'];

    const dependencies = {
      "react": "^18.2.0",
      "react-dom": "^18.2.0",
      "react-router-dom": "^6.22.3",
      "axios": "^1.6.8",
      "lucide-react": "^0.344.0",
      "recharts": "^2.12.2",
      "clsx": "^2.1.0",
      "tailwind-merge": "^2.2.1",
      "date-fns": "^3.3.1",
      "html-to-image": "1.11.11",
    };

    for (const pkg of detectedPackages) {
      if (!dependencies[pkg]) {
        dependencies[pkg] = "latest";
      }
    }

    return { sandpackFiles: files, sandpackDeps: dependencies };
  }, [rawFiles, tableData, state]);

  const deviceStyles = {
    desktop: { width: '100%', height: '700px', borderRadius: '12px' },
    laptop: { maxWidth: '1024px', width: '100%', height: '680px', borderRadius: '14px', margin: '0 auto' },
    tablet: { maxWidth: '768px', width: '100%', height: '680px', borderRadius: '24px', border: '10px solid #1e293b', margin: '0 auto' },
    mobile: { maxWidth: '380px', width: '100%', height: '680px', borderRadius: '36px', border: '12px solid #1e293b', margin: '0 auto' },
  };

  if (loading) {
    return (
      <div style={{ background: '#fff', borderRadius: '16px', border: '1px solid #e2e8f0', padding: '4rem 2rem', textAlign: 'center' }}>
        <div className="spinner" style={{ width: '40px', height: '40px', borderWidth: '3px', margin: '0 auto 1.5rem', borderColor: '#e0e7ff', borderTopColor: '#4f46e5' }} />
        <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#1e293b', margin: '0 0 0.5rem 0' }}>Loading Real Generated UI</h3>
        <p style={{ color: '#64748b', fontSize: '0.9rem', maxWidth: '460px', margin: '0 auto' }}>Building interactive React components for the converted MS Access database...</p>
      </div>
    );
  }

  const fileCount = Object.keys(sandpackFiles || {}).length;

  return (
    <div style={{
      background: '#0f172a',
      borderRadius: '18px',
      border: '1px solid #334155',
      overflow: 'hidden',
      boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.3)',
      marginTop: 0,
    }}>
      {/* Toolbar */}
      <div style={{
        background: 'rgba(15, 23, 42, 0.92)',
        backdropFilter: 'blur(12px)',
        padding: '0.85rem 1.5rem',
        borderBottom: '1px solid #334155',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '1rem',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
          <div style={{ width: '34px', height: '34px', borderRadius: '9px', background: 'linear-gradient(135deg, #0ea5e9, #6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.1rem' }}>
            ⚙️
          </div>
          <div>
            <div style={{ fontWeight: 800, fontSize: '0.95rem', color: '#f8fafc' }}>
              Real Generated UI
            </div>
            <div style={{ fontSize: '0.72rem', color: '#94a3b8', marginTop: '2px' }}>
              {fileCount} files loaded · Direct Vite output
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', background: '#1e293b', padding: '3px', borderRadius: '10px', border: '1px solid #334155' }}>
          {[
            { key: 'desktop', label: 'Desktop', icon: '🖥️' },
            { key: 'laptop', label: 'Laptop', icon: '💻' },
            { key: 'tablet', label: 'Tablet', icon: '📱' },
            { key: 'mobile', label: 'Mobile', icon: '📲' },
          ].map(d => (
            <button
              key={d.key}
              onClick={() => setDevice(d.key)}
              style={{
                padding: '0.4rem 0.75rem',
                border: 'none',
                borderRadius: '7px',
                cursor: 'pointer',
                fontSize: '0.75rem',
                fontWeight: 600,
                background: device === d.key ? '#3b82f6' : 'transparent',
                color: device === d.key ? '#fff' : '#94a3b8',
              }}
            >
              <span>{d.icon} {d.label}</span>
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <div style={{ display: 'flex', background: '#1e293b', padding: '3px', borderRadius: '10px', border: '1px solid #334155' }}>
            {[
              { key: 'preview', label: 'Preview', icon: '👁️' },
              { key: 'split', label: 'Split', icon: '◫' },
              { key: 'code', label: 'Code', icon: '💻' },
            ].map(m => (
              <button
                key={m.key}
                onClick={() => setViewMode(m.key)}
                style={{
                  padding: '0.4rem 0.75rem',
                  border: 'none',
                  borderRadius: '7px',
                  cursor: 'pointer',
                  fontSize: '0.75rem',
                  fontWeight: 600,
                  background: viewMode === m.key ? '#4f46e5' : 'transparent',
                  color: viewMode === m.key ? '#fff' : '#94a3b8',
                }}
              >
                <span>{m.icon} {m.label}</span>
              </button>
            ))}
          </div>

          <button
            onClick={handleCopyImage}
            disabled={viewMode === 'code' || copyState.status === 'working'}
            style={{
              background: copyState.status === 'done' ? '#065f46' : '#1e293b',
              border: `1px solid ${copyState.status === 'done' ? '#10b981' : '#334155'}`,
              borderRadius: '10px',
              color: copyState.status === 'done' ? '#d1fae5' : '#e2e8f0',
              padding: '0.45rem 0.75rem',
              cursor: 'pointer',
              fontSize: '0.75rem',
              fontWeight: 600,
            }}
          >
            <span>{copyState.status === 'done' ? '✓' : '📋'} {copyState.status === 'done' ? 'Copied' : 'Copy Image'}</span>
          </button>

          <button
            onClick={() => setReloadKey(k => k + 1)}
            style={{
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '10px',
              color: '#94a3b8',
              padding: '0.45rem 0.75rem',
              cursor: 'pointer',
              fontSize: '0.75rem',
              fontWeight: 600,
            }}
          >
            ↺ Reset
          </button>
        </div>
      </div>

      {/* Frame */}
      <div style={{ background: '#090d16', padding: device === 'desktop' ? '0' : '2rem 1.5rem', minHeight: '700px', display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
        <div ref={frameRef} style={{ ...deviceStyles[device], background: '#fff', overflow: 'hidden' }}>
          <SandpackProvider
            key={`${jobId}-${reloadKey}`}
            template="react"
            theme="dark"
            files={sandpackFiles}
            customSetup={{
              entry: '/src/main.jsx',
              dependencies: sandpackDeps,
            }}
            options={{
              recompileMode: 'delayed',
              recompileDelay: 400,
              activeFile: Object.keys(sandpackFiles).find(p => /^\/src\/App\.[jt]sx?$/.test(p)) || '/src/main.jsx',
              visibleFiles: Object.keys(sandpackFiles).filter(p => /^\/src\/(App|main)\.[jt]sx?$/.test(p)),
            }}
          >
            <SandpackLayout style={{ height: '100%', minHeight: deviceStyles[device].height, border: 'none' }}>
              {(viewMode === 'code' || viewMode === 'split') && (
                <SandpackCodeEditor
                  showLineNumbers
                  showInlineErrors
                  showTabs
                  closableTabs
                  style={{ height: deviceStyles[device].height, width: viewMode === 'code' ? '100%' : '48%' }}
                />
              )}
              {(viewMode === 'preview' || viewMode === 'split') && (
                <SandpackPreview
                  showNavigator
                  showRefreshButton
                  showOpenInCodeSandbox={false}
                  style={{ height: deviceStyles[device].height, width: viewMode === 'preview' ? '100%' : '52%', background: '#fff' }}
                />
              )}
            </SandpackLayout>
          </SandpackProvider>
        </div>
      </div>
    </div>
  );
}
