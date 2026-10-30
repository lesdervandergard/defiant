import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import DataTable from "../components/DataTable";
import { SelectField, TextField } from "../components/FormFields";
import Modal from "../components/Modal";
import PatientForm from "../components/PatientForm";
import { Badge, ErrorBanner, Pagination, Spinner } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import { useAuth } from "../hooks/useAuth";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";
import { GENDERS, STATUSES, ageFromDob, label } from "../services/validation";

const PAGE_SIZE = 15;

export default function Patients() {
  const { isClinician } = useAuth();
  const { notify } = useToast();
  const [filters, setFilters] = useState({ q: "", status: "", gender: "" });
  const [query, setQuery] = useState(filters);
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);

  // Debounce free-text search so we don't hit the API on every keystroke.
  useEffect(() => {
    const t = setTimeout(() => {
      setQuery(filters);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [filters]);

  const { data, loading, error, reload } = useAsync(
    () => api.patients({ ...query, page, page_size: PAGE_SIZE }),
    [query, page]
  );

  const columns = [
    { key: "mrn", header: "MRN" },
    {
      key: "name",
      header: "Name",
      render: (p) => <Link to={`/patients/${p.id}`}>{p.last_name}, {p.first_name}</Link>,
    },
    { key: "age", header: "Age", render: (p) => ageFromDob(p.date_of_birth) },
    { key: "gender", header: "Gender", render: (p) => label(p.gender) },
    { key: "status", header: "Status", render: (p) => <Badge value={p.status} /> },
  ];

  const create = async (payload) => {
    await api.createPatient(payload);
    setCreating(false);
    notify("Patient created");
    reload();
  };

  return (
    <>
      <div className="page-head">
        <h1>Patients</h1>
        {isClinician && (
          <button className="btn btn-primary" onClick={() => setCreating(true)}>
            + New patient
          </button>
        )}
      </div>
      <section className="card">
        <div className="filters">
          <TextField label="Search" type="search" placeholder="Name or MRN" value={filters.q}
            onChange={(q) => setFilters({ ...filters, q })} />
          <SelectField label="Status" value={filters.status} options={STATUSES} format={label} placeholder="All"
            onChange={(status) => setFilters({ ...filters, status })} />
          <SelectField label="Gender" value={filters.gender} options={GENDERS} format={label} placeholder="All"
            onChange={(gender) => setFilters({ ...filters, gender })} />
        </div>
        <ErrorBanner message={error} />
        {loading && !data ? (
          <Spinner />
        ) : (
          data && (
            <>
              <DataTable columns={columns} rows={data.items} caption="Patients" empty="No patients match your filters" />
              <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={setPage} />
            </>
          )
        )}
      </section>
      {creating && (
        <Modal title="New patient" onClose={() => setCreating(false)}>
          <PatientForm onSubmit={create} onCancel={() => setCreating(false)} />
        </Modal>
      )}
    </>
  );
}
