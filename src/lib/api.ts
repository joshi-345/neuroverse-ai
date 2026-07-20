/**
 * POST a JSON body to a NeuroVerse API endpoint and return the parsed JSON response.
 * Throws an Error with `errorMessage` when the response status is not OK.
 */
export async function postJson<T = unknown>(
  path: string,
  body: unknown,
  errorMessage: string,
): Promise<T> {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    throw new Error(errorMessage);
  }

  return response.json() as Promise<T>;
}
