
const API_BASE = '/api'

function queryString(values) {
  return new URLSearchParams(
    Object.entries(values).filter(
      ([, value]) =>
        value !== null &&
        value !== undefined &&
        value !== ''
    )
  ).toString()
}

async function request(path, options = {}) {
  let response

  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        Accept: 'application/json',
        ...options.headers,
      },
    })
  } catch (error) {
    if (error?.name === 'AbortError') throw error

    throw new Error(
      'Tidak dapat terhubung ke FastAPI. Periksa server backend pada port 8000.',
      { cause: error }
    )
  }

  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    const detail = payload?.detail

    const description =
      typeof detail === 'string'
        ? detail
        : detail == null
          ? ''
          : JSON.stringify(detail)

    throw new Error(
      description || `Permintaan API gagal (HTTP ${response.status}).`
    )
  }

  try {
    return await response.json()
  } catch (error) {
    throw new Error(
      'Backend tidak mengembalikan JSON yang valid.',
      { cause: error }
    )
  }
}

export const api = {
  search({
    query,
    model = 'bm25',
    expand = false,
    topK = 10,
    signal,
  }) {
    return request(
      `/search?${queryString({
        q: query,
        model,
        expand,
        top_k: topK,
      })}`,
      { signal }
    )
  },

  rocchio({
    query,
    relevantDocIds,
    nonRelevantDocIds,
    signal,
  }) {
    return request('/feedback/rocchio', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        query,
        relevant_doc_ids: relevantDocIds,
        non_relevant_doc_ids: nonRelevantDocIds,
        alpha: 1.0,
        beta: 0.75,
        gamma: 0.15,
      }),
      signal,
    })
  },

  preprocessing(text, signal) {
    return request(
      `/inspect/preprocessing?${queryString({ text })}`,
      { signal }
    )
  },

  postingList(term, index = 'wisata_custom', signal) {
    return request(
      `/inspect/posting-list?${queryString({ term, index })}`,
      { signal }
    )
  },

  evaluation(signal) {
    return request('/evaluation', { signal })
  },

  health(signal) {
    return request('/health', { signal })
  },
}
