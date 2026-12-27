// The only file that talks to the server (clinical/api.py).

export async function call(path, body) {
  const request = body && { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) };
  let response;
  try {
    response = await fetch(path, request);
  } catch {
    throw new Error("The server is not responding. Check that it is still running, then try again.");
  }
  if (response.status === 422) {
    const { problems } = await response.json();
    throw new Error(problems.map((p) => `${p.field || "Query"}: ${p.problem}`).join(". "));
  }
  if (!response.ok && response.status !== 403) throw new Error("The server had a problem with this request.");
  return response.json();   // 403 is a refused count, which is a normal answer here
}
