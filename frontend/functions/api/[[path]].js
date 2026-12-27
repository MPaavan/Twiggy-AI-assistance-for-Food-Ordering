export const onRequest = ({ request, env }) => {
  const url = new URL(request.url);
  return fetch(new Request(env.BACKEND_URL + url.pathname + url.search, request));
};
