const from = new URLSearchParams(location.search).get("from");
if (from) {
  const name = Array.from(from.replace(/[\p{C}\u202A-\u202E\u2066-\u2069]/gu, "").trim()).slice(0, 40).join("");
  if (name) document.getElementById("title").textContent = name + " invited you to Sahayak";
}
