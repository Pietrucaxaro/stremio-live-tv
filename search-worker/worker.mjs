// Optional Stremio search endpoint. GitHub Pages remains the catalogue/stream source.
const PAGES = 'https://pietrucaxaro.github.io/stremio-live-tv';
const SEARCH_ID = 'dlatv_search';
const COUNTRIES = ['mt', 'it', 'es', 'uk'];
const CORS = { 'Access-Control-Allow-Origin': '*' };

function json(value, status = 200) {
  return new Response(JSON.stringify(value), {
    status,
    headers: { ...CORS, 'Content-Type': 'application/json; charset=utf-8' },
  });
}

async function pagesJson(path) {
  const response = await fetch(PAGES + path);
  if (!response.ok) throw new Error('GitHub Pages returned ' + response.status);
  return response.json();
}

function normalized(value) {
  return value.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase()
    .replace(/[^\p{L}\p{N}+]+/gu, '');
}

async function search(extra) {
  const query = new URLSearchParams(extra).get('search') ?? '';
  if (query.length > 100) return json({ metas: [] });
  const wanted = normalized(query);
  if (!wanted || wanted.length < 2) return json({ metas: [] });
  const rows = await Promise.all(COUNTRIES.map(country =>
    pagesJson('/catalog/tv/dlatv_' + country + '.json')));
  const metas = Array.from(new Map(rows.flatMap(row => row.metas)
    .filter(meta => normalized(meta.name).includes(wanted))
    .map(meta => [meta.id, meta])).values());
  // An exact channel name takes priority over partial results.
  metas.sort((a, b) => Number(normalized(b.name) === wanted) -
    Number(normalized(a.name) === wanted));
  return json({ metas });
}

export default {
  async fetch(request) {
    if (request.method !== 'GET') return json({ error: 'Method not allowed' }, 405);
    const path = new URL(request.url).pathname;
    try {
      if (path === '/manifest.json') {
        const manifest = await pagesJson(path);
        const [major, minor] = manifest.version.split('.').map(Number);
        return json({
          ...manifest,
          version: `${major}.${minor + 1}.0`,
          catalogs: [...manifest.catalogs, {
            id: SEARCH_ID,
            type: 'tv',
            name: 'Live TV channels',
            extra: [{ name: 'search', isRequired: true }],
          }],
        });
      }
      const match = /^\/catalog\/tv\/dlatv_search\/([^/]+)\.json$/.exec(path);
      if (match) return await search(match[1]);
      if (path === '/catalog/tv/dlatv_search.json') return json({ metas: [] });
      if (/^\/(?:catalog\/tv\/dlatv_(?:mt|it|es|uk)|(?:meta|stream)\/tv\/dlatv_[a-z0-9_]+)\.json$/.test(path)) {
        const response = await fetch(PAGES + path);
        const headers = new Headers(response.headers);
        headers.set('Access-Control-Allow-Origin', '*');
        return new Response(response.body, { status: response.status, headers });
      }
      return json({ error: 'Not found' }, 404);
    } catch {
      return json({ error: 'Live TV catalogue unavailable' }, 502);
    }
  },
};
