import { useEffect, useMemo, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { api, ApiError } from '../api/client';
import type { Upload } from '../api/types';
import { useAuth } from '../auth/AuthContext';
import { MAX_UPLOAD_BYTES } from '../config';
import { formatBytes } from '../format';

const NAME_OK = /\.(log|txt)(\.\d{1,3})?$/i;

function timeZones(): string[] {
  const supported =
    typeof Intl.supportedValuesOf === 'function' ? Intl.supportedValuesOf('timeZone') : [];
  return Array.from(new Set(['UTC', ...supported]));
}

type Errors = Partial<Record<'file' | 'source_name' | 'timezone' | 'assumed_year', string>>;

export default function UploadPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [sourceName, setSourceName] = useState('');
  const [timezone, setTimezone] = useState('UTC');
  const [year, setYear] = useState(String(new Date().getFullYear()));
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<{ text: string; existingId?: number } | null>(null);
  const [pending, setPending] = useState(false);
  const alertRef = useRef<HTMLDivElement>(null);
  const zones = useMemo(() => timeZones(), []);

  const showAlert = formError !== null || Object.keys(errors).length > 0;
  useEffect(() => {
    if (showAlert) alertRef.current?.focus();
  }, [showAlert, errors, formError]);

  if (user?.role === 'viewer') {
    return (
      <section className="status-panel" role="alert">
        <h1>Upload a log</h1>
        <p>Your role (Viewer) is read-only, so you cannot upload logs.</p>
        <Link to="/logs/uploads">Go to upload history</Link>
      </section>
    );
  }

  function validate(): Errors {
    const found: Errors = {};
    if (!file) found.file = 'Choose a log file.';
    else if (!NAME_OK.test(file.name))
      found.file = 'Only .log and .txt files (for example auth.log) are accepted.';
    else if (file.size === 0) found.file = 'The file is empty.';
    else if (file.size > MAX_UPLOAD_BYTES) {
      found.file = `The file is ${formatBytes(file.size)}; the limit is ${formatBytes(MAX_UPLOAD_BYTES)}.`;
    }
    if (!sourceName.trim()) found.source_name = 'Enter a name for this log source.';
    if (!zones.includes(timezone.trim()))
      found.timezone = 'Choose a valid time zone, for example UTC or Asia/Kolkata.';
    const yearNumber = Number(year);
    if (
      !Number.isInteger(yearNumber) ||
      yearNumber < 1990 ||
      yearNumber > new Date().getFullYear() + 1
    ) {
      found.assumed_year = 'Enter a four-digit year.';
    }
    return found;
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setFormError(null);
    const found = validate();
    setErrors(found);
    if (Object.keys(found).length > 0 || !file) return;

    const body = new FormData();
    body.append('file', file);
    body.append('log_type', 'auth_log');
    body.append('source_name', sourceName.trim());
    body.append('timezone', timezone.trim());
    body.append('assumed_year', year);
    setPending(true);
    try {
      const upload = await api<Upload>('/uploads/', { method: 'POST', body });
      navigate(`/logs/uploads/${upload.id}`);
    } catch (error) {
      setPending(false);
      if (error instanceof ApiError && error.code === 'validation_error' && error.fields) {
        const fromServer: Errors = {};
        for (const [name, messages] of Object.entries(error.fields)) {
          const first = Array.isArray(messages) ? String(messages[0]) : String(messages);
          fromServer[name as keyof Errors] = first;
        }
        setErrors(fromServer);
      } else if (error instanceof ApiError && error.code === 'duplicate_upload') {
        const existing = error.details?.existing_upload_id;
        setFormError({
          text: error.message,
          existingId: typeof existing === 'number' ? existing : undefined,
        });
      } else if (error instanceof ApiError && error.code === 'network_error') {
        setFormError({ text: 'Could not reach the server. Check your connection and try again.' });
      } else if (error instanceof ApiError && error.code === 'rate_limited') {
        setFormError({ text: 'Too many uploads in a short time. Please wait and try again.' });
      } else if (error instanceof ApiError) {
        setFormError({ text: error.message });
      } else {
        setFormError({ text: 'The upload failed. Please try again.' });
      }
    }
  }

  const fieldProps = (name: keyof Errors, hintId?: string) => ({
    'aria-invalid': errors[name] ? true : undefined,
    'aria-describedby':
      [hintId, errors[name] ? `${name}-error` : undefined].filter(Boolean).join(' ') || undefined,
  });
  const fieldError = (name: keyof Errors) =>
    errors[name] ? (
      <p id={`${name}-error`} className="field-error">
        <strong>Error:</strong> {errors[name]}
      </p>
    ) : null;

  return (
    <section aria-labelledby="upload-heading">
      <h1 id="upload-heading">Upload a log</h1>
      <p className="hint">
        Linux authentication logs (for example <code>/var/log/auth.log</code>), up to{' '}
        {formatBytes(MAX_UPLOAD_BYTES)}. Use only logs from systems you own or are authorised to
        analyse.
      </p>
      {showAlert && (
        <div ref={alertRef} role="alert" tabIndex={-1} className="form-error">
          <strong>Error:</strong>{' '}
          {formError ? formError.text : 'Please correct the highlighted fields.'}
          {formError?.existingId !== undefined && (
            <>
              {' '}
              <Link to={`/logs/uploads/${formError.existingId}`}>View the existing upload</Link>
            </>
          )}
        </div>
      )}
      <form onSubmit={onSubmit} noValidate className="form-grid">
        <div className="field">
          <label htmlFor="file">Log file</label>
          <input
            id="file"
            name="file"
            type="file"
            accept=".log,.txt,text/plain"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            {...fieldProps('file', 'file-hint')}
          />
          <p id="file-hint" className="hint">
            {file ? `${file.name} (${formatBytes(file.size)})` : '.log or .txt'}
          </p>
          {fieldError('file')}
        </div>
        <div className="field">
          <label htmlFor="log_type">Log type</label>
          <select id="log_type" name="log_type" defaultValue="auth_log">
            <option value="auth_log">Linux authentication log (auth.log)</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="source_name">Log source name</label>
          <input
            id="source_name"
            name="source_name"
            type="text"
            maxLength={100}
            value={sourceName}
            onChange={(e) => setSourceName(e.target.value)}
            {...fieldProps('source_name', 'source-hint')}
          />
          <p id="source-hint" className="hint">
            For example the host name, such as web01. New names create a new source.
          </p>
          {fieldError('source_name')}
        </div>
        <div className="field">
          <label htmlFor="timezone">Time zone of the log</label>
          <input
            id="timezone"
            name="timezone"
            type="text"
            list="timezone-list"
            autoComplete="off"
            value={timezone}
            onChange={(e) => setTimezone(e.target.value)}
            {...fieldProps('timezone', 'timezone-hint')}
          />
          <datalist id="timezone-list">
            {zones.map((zone) => (
              <option key={zone} value={zone} />
            ))}
          </datalist>
          <p id="timezone-hint" className="hint">
            The time zone of the server that wrote the log (most servers use UTC). Timestamps in
            auth.log have no zone, so a wrong choice shifts every time.
          </p>
          {fieldError('timezone')}
        </div>
        <div className="field">
          <label htmlFor="assumed_year">Year of the log</label>
          <input
            id="assumed_year"
            name="assumed_year"
            type="number"
            inputMode="numeric"
            value={year}
            onChange={(e) => setYear(e.target.value)}
            {...fieldProps('assumed_year', 'year-hint')}
          />
          <p id="year-hint" className="hint">
            Classic auth.log timestamps have no year. Enter the year of the first line; the year
            advances automatically if the log crosses into January.
          </p>
          {fieldError('assumed_year')}
        </div>
        <button type="submit" className="button" disabled={pending}>
          {pending ? 'Uploading…' : 'Upload and analyse'}
        </button>
      </form>
    </section>
  );
}
