import { describe, expect, it } from "vitest";

import { errorMessage } from "./api";

describe("errorMessage", () => {
  it("uses a plain FastAPI detail string", () => {
    expect(errorMessage({ detail: "Incorrect email or password" }, 401)).toBe(
      "Incorrect email or password",
    );
  });

  it("names the field for validation errors", () => {
    const body = { detail: [{ loc: ["body", "score"], msg: "Input should be a valid number" }] };
    expect(errorMessage(body, 422)).toBe("score: Input should be a valid number");
  });

  it("falls back to the status code", () => {
    expect(errorMessage(undefined, 503)).toBe("Request failed (503)");
  });
});
