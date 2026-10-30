import { useState } from "react";
import { CountBarChart, TrendChart } from "../components/Charts";
import { SelectField, TextField } from "../components/FormFields";
import { ErrorBanner, Spinner } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import { CATEGORIES, STATUSES, label } from "../services/validation";

const toBars = (obj, fmt = label) => Object.entries(obj).map(([k, count]) => ({ name: fmt(k), count }));

export default function Reports() {
  const { notify } = useToast();
  const [months, setMonths] = useState("6");
  const [exp, setExp] = useState({ category: "", start: "", end: "", status: "" });
  const { data, loading, error } = useAsync(() => api.analytics(months), [months]);

  const run = (fn) => fn().catch((e) => notify(e.message, "error"));

  return (
    <>
      <div className="page-head">
        <h1>Reports &amp; analytics</h1>
        <SelectField label="Trend window" value={months} options={["3", "6", "12", "24"]} format={(m) => `${m} months`} onChange={setMonths} />
      </div>
      <ErrorBanner message={error} />
      {loading && !data ? <Spinner /> : data && (
        <>
          <section className="card">
            <h2>Record volume</h2>
            <TrendChart data={data.records_trend} />
          </section>
          <div className="grid two">
            <section className="card"><h2>Records by category</h2><CountBarChart data={toBars(data.records_by_category)} /></section>
            <section className="card"><h2>Records by priority</h2><CountBarChart color="#b45309" data={toBars(data.records_by_priority)} /></section>
            <section className="card"><h2>Patients by age group</h2><CountBarChart color="#1d4ed8" xKey="label" data={data.patients_by_age} /></section>
            <section className="card"><h2>Patients by gender</h2><CountBarChart color="#6d28d9" data={toBars(data.patients_by_gender)} /></section>
          </div>
        </>
      )}
      <section className="card">
        <h2>Export data (CSV)</h2>
        <div className="filters">
          <SelectField label="Record category" value={exp.category} options={CATEGORIES} format={label} placeholder="All" onChange={(category) => setExp({ ...exp, category })} />
          <TextField label="From" type="date" value={exp.start} onChange={(start) => setExp({ ...exp, start })} />
          <TextField label="To" type="date" value={exp.end} onChange={(end) => setExp({ ...exp, end })} />
          <button className="btn btn-primary" onClick={() => run(() => api.exportRecords({ category: exp.category, start: exp.start, end: exp.end }))}>
            Export records
          </button>
        </div>
        <div className="filters">
          <SelectField label="Patient status" value={exp.status} options={STATUSES} format={label} placeholder="All" onChange={(status) => setExp({ ...exp, status })} />
          <button className="btn btn-primary" onClick={() => run(() => api.exportPatients({ status: exp.status }))}>
            Export patients
          </button>
        </div>
        <p className="muted">Exports are recorded in the audit log.</p>
      </section>
    </>
  );
}
