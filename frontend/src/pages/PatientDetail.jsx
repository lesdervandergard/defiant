import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { SelectField } from "../components/FormFields";
import Modal from "../components/Modal";
import PatientForm from "../components/PatientForm";
import RecordForm from "../components/RecordForm";
import { Badge, ErrorBanner, Spinner } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import { useAuth } from "../hooks/useAuth";
import { useToast } from "../hooks/useToast";
import { api, downloadFile } from "../services/api";
import { CATEGORIES, ageFromDob, label } from "../services/validation";

function RecordCard({ record, canEdit, onEdit, onChanged }) {
  const { notify } = useToast();
  const run = async (fn, msg) => {
    try {
      await fn();
      if (msg) notify(msg);
      onChanged();
    } catch (e) {
      notify(e.message, "error");
    }
  };
  const upload = (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (file) run(() => api.upload(record.id, file), "Attachment uploaded");
  };

  return (
    <article className="record">
      <header>
        <div>
          <Badge value={record.category} /> <Badge value={record.priority} />
          <h3>{record.title}</h3>
        </div>
        <time dateTime={record.created_at}>{new Date(record.created_at).toLocaleString()}</time>
      </header>
      {record.content && <p className="record-content">{record.content}</p>}
      {record.attachments.length > 0 && (
        <ul className="attachments">
          {record.attachments.map((a) => (
            <li key={a.id}>
              <button className="link-btn" onClick={() => downloadFile(`/attachments/${a.id}`, a.original_name).catch((e) => notify(e.message, "error"))}>
                📎 {a.original_name}
              </button>
              <span className="muted"> {(a.size_bytes / 1024).toFixed(1)} KB</span>
              {canEdit && (
                <button className="link-btn danger" aria-label={`Remove ${a.original_name}`}
                  onClick={() => run(() => api.deleteAttachment(a.id), "Attachment removed")}>
                  remove
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      {canEdit && (
        <footer className="record-actions">
          <button className="btn btn-ghost" onClick={() => onEdit(record)}>Edit</button>
          <label className="btn btn-ghost file-btn">
            Attach file
            <input type="file" hidden accept=".pdf,.png,.jpg,.jpeg,.txt" onChange={upload} />
          </label>
          <button className="btn btn-danger-ghost"
            onClick={() => window.confirm("Delete this record?") && run(() => api.deleteRecord(record.id), "Record deleted")}>
            Delete
          </button>
        </footer>
      )}
    </article>
  );
}

export default function PatientDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, isClinician } = useAuth();
  const { notify } = useToast();
  const [category, setCategory] = useState("");
  const [modal, setModal] = useState(null); // {type: 'patient'|'record', record?}

  const patient = useAsync(() => api.patient(id), [id]);
  const records = useAsync(() => api.records(id, { category }), [id, category]);

  if (patient.loading && !patient.data) return <Spinner />;
  if (patient.error) return <ErrorBanner message={patient.error} />;
  const p = patient.data;

  const savePatient = async (payload) => {
    await api.updatePatient(id, payload);
    setModal(null);
    notify("Patient updated");
    patient.reload();
  };
  const saveRecord = async (payload) => {
    if (modal.record) await api.updateRecord(modal.record.id, payload);
    else await api.createRecord(id, payload);
    setModal(null);
    notify("Record saved");
    records.reload();
  };
  const removePatient = async () => {
    if (!window.confirm("Permanently delete this patient and all of their records?")) return;
    await api.deletePatient(id);
    notify("Patient deleted");
    navigate("/patients");
  };

  return (
    <>
      <p><Link to="/patients">← All patients</Link></p>
      <div className="page-head">
        <h1>{p.first_name} {p.last_name} <Badge value={p.status} /></h1>
        <div className="actions">
          {isClinician && <button className="btn btn-ghost" onClick={() => setModal({ type: "patient" })}>Edit</button>}
          {user.role === "admin" && <button className="btn btn-danger-ghost" onClick={removePatient}>Delete</button>}
        </div>
      </div>
      <section className="card">
        <dl className="details">
          <div><dt>MRN</dt><dd>{p.mrn}</dd></div>
          <div><dt>Date of birth</dt><dd>{p.date_of_birth} ({ageFromDob(p.date_of_birth)} yrs)</dd></div>
          <div><dt>Gender</dt><dd>{label(p.gender)}</dd></div>
          <div><dt>Phone</dt><dd>{p.phone || "—"}</dd></div>
          <div><dt>Email</dt><dd>{p.email || "—"}</dd></div>
          <div><dt>Address</dt><dd>{p.address || "—"}</dd></div>
        </dl>
        <h3>Medical history</h3>
        <p className="record-content">{p.medical_history || "No history recorded."}</p>
      </section>

      <div className="page-head">
        <h2>Healthcare records</h2>
        <div className="actions">
          <SelectField label="Category" value={category} options={CATEGORIES} format={label} placeholder="All categories" onChange={setCategory} />
          {isClinician && <button className="btn btn-primary" onClick={() => setModal({ type: "record" })}>+ New record</button>}
        </div>
      </div>
      <ErrorBanner message={records.error} />
      {records.loading && !records.data ? <Spinner /> : records.data?.length === 0 ? (
        <p className="empty">No records found.</p>
      ) : (
        records.data?.map((r) => (
          <RecordCard key={r.id} record={r} canEdit={isClinician}
            onEdit={(record) => setModal({ type: "record", record })} onChanged={records.reload} />
        ))
      )}

      {modal?.type === "patient" && (
        <Modal title="Edit patient" onClose={() => setModal(null)}>
          <PatientForm initial={p} onSubmit={savePatient} onCancel={() => setModal(null)} />
        </Modal>
      )}
      {modal?.type === "record" && (
        <Modal title={modal.record ? "Edit record" : "New record"} onClose={() => setModal(null)}>
          <RecordForm initial={modal.record} onSubmit={saveRecord} onCancel={() => setModal(null)} />
        </Modal>
      )}
    </>
  );
}
