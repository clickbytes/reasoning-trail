// Resolve {{path.to.value|fmt}} placeholders against window.DATA. A missing key throws:
// a number on the page must come from data.js, never be typed into a text.
(function () {
  const nf = (d) => new Intl.NumberFormat("pl-PL", { maximumFractionDigits: d, minimumFractionDigits: d });
  const SUP = { "-": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };
  const sup = (e) => String(e).split("").map((c) => SUP[c] || c).join("");
  const FMT = {
    int: (v) => nf(0).format(v),
    f1: (v) => nf(1).format(v),
    f2: (v) => nf(2).format(v),
    sci: (v) => { const [m, e] = v.toExponential(1).split("e"); return nf(1).format(+m) + "×10" + sup(+e); },
  };

  function lookup(path) {
    return path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), window.DATA);
  }

  function resolve(text) {
    return String(text).replace(/\{\{\s*([^}|\s]+)\s*(?:\|\s*(\w+)\s*)?\}\}/g, (_, path, fmt) => {
      const v = lookup(path);
      if (v === undefined || v === null) throw new Error("missing data key: " + path);
      if (typeof v !== "number") return String(v);
      return (FMT[fmt] || FMT.int)(v);
    });
  }

  window.RT = { resolve, lookup, FMT, nf, sup };
  if (typeof module !== "undefined") module.exports = window.RT;
})();
