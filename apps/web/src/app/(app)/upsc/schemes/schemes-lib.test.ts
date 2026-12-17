import { describe, expect, it } from "vitest";

import { EMPTY_FORM, parseCodes, parseNumber, toForm, toSchemeData } from "./schemes-lib";

describe("schemes-lib", () => {
  it("parses numbers without guessing", () => {
    expect(parseNumber("")).toBeNull();
    expect(parseNumber(" 60 ")).toBe(60);
    expect(parseNumber("abc")).toBeNull();
    expect(parseNumber("2500.5")).toBe(2500.5);
  });

  it("splits and de-duplicates syllabus codes", () => {
    expect(parseCodes("gs2.2.1, GS2.2.1\nGS3.1.1  ")).toEqual(["GS2.2.1", "GS3.1.1"]);
  });

  it("a blank form saves a blank card with no provenance", () => {
    const data = toSchemeData(EMPTY_FORM);
    expect(data.launch_year).toBeNull();
    expect(data.outlay_crore).toBeNull();
    expect(data.scheme_type).toBeNull();
    expect(data.provenance).toEqual({});
  });

  it("verified is dropped without a source, and a source without a value is dropped", () => {
    const form = structuredClone(EMPTY_FORM);
    form.outlay_crore = "1000";
    form.provenance.outlay_crore = { source: "", source_url: "", verified: true };
    form.provenance.launch_year = { source: "PIB", source_url: "", verified: true }; // no value
    expect(toSchemeData(form).provenance).toEqual({});
    form.provenance.outlay_crore = { source: " Budget ", source_url: "", verified: true };
    expect(toSchemeData(form).provenance.outlay_crore).toEqual({ source: "Budget", source_url: "", verified: true });
  });

  it("round-trips a card through the form", () => {
    const form = structuredClone(EMPTY_FORM);
    form.title = "Test Scheme";
    form.launch_year = "2020";
    form.scheme_type = "CSS";
    form.funding_centre_pct = "60";
    form.criticisms = "a\n\nb";
    form.logframe.inputs = "Budget";
    const data = toSchemeData(form);
    expect(data.criticisms).toEqual(["a", "b"]);
    const back = toForm("Test Scheme", data);
    expect(back.launch_year).toBe("2020");
    expect(back.criticisms).toBe("a\nb");
    expect(back.logframe.inputs).toBe("Budget");
  });
});
