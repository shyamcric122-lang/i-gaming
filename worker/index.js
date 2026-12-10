// Redirect apex -> www (canonical host), then serve static assets.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === "igamingdeveloper.com") {
      url.hostname = "www.igamingdeveloper.com";
      return Response.redirect(url.toString(), 301);
    }
    return env.ASSETS.fetch(request);
  },
};
