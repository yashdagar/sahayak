const from = new URLSearchParams(location.search).get("from");
if (from) {
  const name = from.trim().slice(0, 40);
  if (name) document.getElementById("title").textContent = name + " invited you to Sahayak";
}
