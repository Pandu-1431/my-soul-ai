import { describe, expect, it } from "vitest";

import { EMPTY_FORM, parseLines, parseStakeholders, stakeholdersToText, toCaseData, toForm } from "./cases-lib";

describe("parseLines", () => {
  it("trims and drops blank lines", () => {
    expect(parseLines("  a \n\n b\n   \n")).toEqual(["a", "b"]);
  });
});

describe("stakeholders", () => {
  it("splits on the first colon only", () => {
    expect(parseStakeholders("Citizens: need honest spending: urgently\nJunior officer")).toEqual([
      { name: "Citizens", interest: "need honest spending: urgently" },
      { name: "Junior officer", interest: "" },
    ]);
  });
  it("round-trips", () => {
    const text = "Citizens: need honest spending\nJunior officer";
    expect(stakeholdersToText(parseStakeholders(text))).toBe(text);
  });
});

describe("toCaseData", () => {
  const form = {
    ...EMPTY_FORM,
    dilemma: " Obey or report? ",
    stakeholders: "Citizens: honest spending\nSenior",
    options: [
      { title: "Report", pros: "lawful", cons: "", addresses: ["citizens", "Gone"] },
      { title: "", pros: "ignored", cons: "", addresses: [] },
      { title: "Stay silent", pros: "", cons: "", addresses: ["Senior"] },
    ],
    chosen: "Report",
  };

  it("drops untitled options and unknown stakeholder links", () => {
    const data = toCaseData(form);
    expect(data.options.map((o) => o.title)).toEqual(["Report", "Stay silent"]);
    expect(data.options[0].addresses).toEqual(["citizens"]);
    expect(data.dilemma).toBe("Obey or report?");
  });
  it("clears a chosen option that no longer exists", () => {
    expect(toCaseData({ ...form, chosen: "Deleted" }).chosen).toBe("");
  });
  it("loads a saved case back into the form", () => {
    const back = toForm("My case", toCaseData(form));
    expect(back.title).toBe("My case");
    expect(back.stakeholders).toBe("Citizens: honest spending\nSenior");
    expect(back.options).toHaveLength(2);
  });
  it("gives an empty case two blank options", () => {
    expect(toForm("x", { ...toCaseData(EMPTY_FORM) }).options).toHaveLength(2);
  });
});
