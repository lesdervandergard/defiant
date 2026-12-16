import { describe, expect, it } from "vitest";
import {
  ageFromDob, label, validateLogin, validatePassword, validatePatient, validateRecord, validateRegistration,
} from "../services/validation";

const STRONG = ["Aa1", "!", Math.random().toString(36).slice(2, 12)].join("");

describe("validation", () => {
  it("validates login", () => {
    expect(validateLogin({ email: "bad", password: "" })).toEqual({
      email: "Enter a valid email address",
      password: "Password is required",
    });
    expect(validateLogin({ email: "a@b.co", password: "x" })).toEqual({});
  });

  it.each(["short1!A", "alllowercase1!", "NOLOWERCASE1!", "NoDigitsHere!!", "NoSymbol12345"])(
    "rejects weak password %s", (pw) => expect(validatePassword(pw)).toBeTruthy()
  );

  it("accepts strong password", () => expect(validatePassword(STRONG)).toBeNull());

  it("validates registration confirm mismatch", () => {
    const e = validateRegistration({ full_name: "Jo Bloggs", email: "j@b.co", password: STRONG, confirm: "nope" });
    expect(e).toEqual({ confirm: "Passwords do not match" });
  });

  it("validates patient fields", () => {
    const e = validatePatient({ first_name: "", last_name: " ", date_of_birth: "2999-01-01", email: "x", phone: "abc" });
    expect(Object.keys(e).sort()).toEqual(["date_of_birth", "email", "first_name", "last_name", "phone"]);
    expect(validatePatient({ first_name: "A", last_name: "B", date_of_birth: "1990-01-01", phone: "555-0100" })).toEqual({});
  });

  it("validates records", () => {
    expect(validateRecord({ title: "a", category: "" })).toHaveProperty("title");
    expect(validateRecord({ title: "Checkup", category: "visit_note" })).toEqual({});
  });

  it("formats labels and ages", () => {
    expect(label("lab_result")).toBe("Lab result");
    const y = new Date().getFullYear() - 30;
    expect([29, 30]).toContain(ageFromDob(`${y}-06-15`));
  });
});
