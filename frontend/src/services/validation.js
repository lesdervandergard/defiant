export const GENDERS = ["female", "male", "other", "unknown"];
export const STATUSES = ["active", "inactive", "discharged"];
export const CATEGORIES = [
  "diagnosis", "medication", "lab_result", "visit_note", "immunization", "allergy", "procedure",
];
export const PRIORITIES = ["routine", "important", "critical"];

export const label = (s) => (s ? s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase()) : "");

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validatePassword(pw) {
  if (!pw || pw.length < 10) return "Password must be at least 10 characters";
  if (!/[a-z]/.test(pw) || !/[A-Z]/.test(pw) || !/\d/.test(pw) || !/[^\w\s]/.test(pw))
    return "Password must include lowercase, uppercase, a digit, and a symbol";
  return null;
}

export function validateLogin({ email, password }) {
  const errors = {};
  if (!EMAIL_RE.test(email || "")) errors.email = "Enter a valid email address";
  if (!password) errors.password = "Password is required";
  return errors;
}

export function validateRegistration({ full_name, email, password, confirm }) {
  const errors = {};
  if (!full_name || full_name.trim().length < 2) errors.full_name = "Enter your full name";
  if (!EMAIL_RE.test(email || "")) errors.email = "Enter a valid email address";
  const pw = validatePassword(password);
  if (pw) errors.password = pw;
  if (password !== confirm) errors.confirm = "Passwords do not match";
  return errors;
}

export function validatePatient(p) {
  const errors = {};
  if (!p.first_name?.trim()) errors.first_name = "First name is required";
  if (!p.last_name?.trim()) errors.last_name = "Last name is required";
  if (!p.date_of_birth) errors.date_of_birth = "Date of birth is required";
  else if (new Date(p.date_of_birth) > new Date()) errors.date_of_birth = "Date of birth cannot be in the future";
  if (p.email && !EMAIL_RE.test(p.email)) errors.email = "Enter a valid email address";
  if (p.phone && !/^[0-9+()\-\s.]*$/.test(p.phone)) errors.phone = "Phone may only contain digits and + ( ) - .";
  return errors;
}

export function validateRecord(r) {
  const errors = {};
  if (!r.title || r.title.trim().length < 2) errors.title = "Title must be at least 2 characters";
  if (!r.category) errors.category = "Select a category";
  return errors;
}

export const ageFromDob = (dob) => {
  const d = new Date(dob);
  const now = new Date();
  let age = now.getFullYear() - d.getFullYear();
  if (now < new Date(now.getFullYear(), d.getMonth(), d.getDate())) age -= 1;
  return age;
};
