import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Protected } from "../App";
import DataTable from "../components/DataTable";
import Modal from "../components/Modal";
import PatientForm from "../components/PatientForm";
import { ToastProvider } from "../hooks/useToast";
import { LoginPage } from "../pages/AuthPages";

const auth = vi.hoisted(() => ({ value: { user: null, loading: false, login: vi.fn() } }));
vi.mock("../hooks/useAuth", () => ({ useAuth: () => auth.value }));

beforeEach(() => {
  auth.value = { user: null, loading: false, login: vi.fn().mockResolvedValue({}) };
});

describe("LoginPage", () => {
  const setup = () =>
    render(
      <MemoryRouter initialEntries={["/login"]}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<div>home</div>} />
        </Routes>
      </MemoryRouter>
    );

  it("shows validation errors and does not call login", async () => {
    setup();
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByText("Enter a valid email address")).toBeInTheDocument();
    expect(screen.getByText("Password is required")).toBeInTheDocument();
    expect(auth.value.login).not.toHaveBeenCalled();
  });

  it("submits credentials and navigates home", async () => {
    setup();
    await userEvent.type(screen.getByLabelText("Email"), "a@b.co");
    await userEvent.type(screen.getByLabelText("Password"), "secret");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    await waitFor(() => expect(auth.value.login).toHaveBeenCalledWith("a@b.co", "secret"));
    expect(await screen.findByText("home")).toBeInTheDocument();
  });

  it("displays server error", async () => {
    auth.value.login.mockRejectedValue(new Error("Invalid email or password"));
    setup();
    await userEvent.type(screen.getByLabelText("Email"), "a@b.co");
    await userEvent.type(screen.getByLabelText("Password"), "x");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password");
  });
});

describe("Protected route", () => {
  const setup = (roles) =>
    render(
      <MemoryRouter initialEntries={["/secret"]}>
        <Routes>
          <Route path="/login" element={<div>login page</div>} />
          <Route path="/" element={<div>home page</div>} />
          <Route path="/secret" element={<Protected roles={roles}><div>secret</div></Protected>} />
        </Routes>
      </MemoryRouter>
    );

  it("redirects anonymous users to login", () => {
    setup();
    expect(screen.getByText("login page")).toBeInTheDocument();
  });
  it("redirects users lacking the role", () => {
    auth.value = { user: { role: "user" }, loading: false };
    setup(["admin"]);
    expect(screen.getByText("home page")).toBeInTheDocument();
  });
  it("renders for permitted role", () => {
    auth.value = { user: { role: "admin" }, loading: false };
    setup(["admin"]);
    expect(screen.getByText("secret")).toBeInTheDocument();
  });
});

describe("PatientForm", () => {
  it("blocks submit with invalid data and submits valid data", async () => {
    const onSubmit = vi.fn().mockResolvedValue();
    render(<PatientForm onSubmit={onSubmit} onCancel={() => {}} />);
    await userEvent.click(screen.getByRole("button", { name: /save patient/i }));
    expect(await screen.findByText("First name is required")).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();

    await userEvent.type(screen.getByLabelText("First name"), "Ada");
    await userEvent.type(screen.getByLabelText("Last name"), "Lovelace");
    await userEvent.type(screen.getByLabelText("Date of birth"), "1990-05-01");
    await userEvent.click(screen.getByRole("button", { name: /save patient/i }));
    await waitFor(() => expect(onSubmit).toHaveBeenCalled());
    expect(onSubmit.mock.calls[0][0]).toMatchObject({ first_name: "Ada", phone: null, status: "active" });
  });
});

describe("shared components", () => {
  it("DataTable renders rows and empty state", () => {
    const cols = [{ key: "name", header: "Name" }];
    const { rerender } = render(<DataTable columns={cols} rows={[{ id: 1, name: "Zed" }]} />);
    expect(screen.getByRole("columnheader", { name: "Name" })).toBeInTheDocument();
    expect(screen.getByText("Zed")).toBeInTheDocument();
    rerender(<DataTable columns={cols} rows={[]} empty="Nothing here" />);
    expect(screen.getByText("Nothing here")).toBeInTheDocument();
  });

  it("Modal closes on Escape", async () => {
    const onClose = vi.fn();
    render(<Modal title="Hi" onClose={onClose}>body</Modal>);
    expect(screen.getByRole("dialog", { name: "Hi" })).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });

  it("ToastProvider renders children", () => {
    render(<ToastProvider><span>child</span></ToastProvider>);
    expect(screen.getByText("child")).toBeInTheDocument();
  });
});
