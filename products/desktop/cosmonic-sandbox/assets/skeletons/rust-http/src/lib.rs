//! Rust HTTP component skeleton for Cosmonic Desktop (WASI **Preview 3**).
//!
//! Starting point for a Path-B `wash build` + `cosmonic_workload_apply` project. It exports the p3
//! `wasi:http/handler@0.3.0` interface (not the p2 `incoming-handler`), so the deployed workload
//! lands on the host's **warm-instance pool** — set `poolSize` on the component for throughput (see
//! `deploy/deploy.yaml` and `references/crds.md`). It demonstrates the three things almost every app
//! needs: serving a static HTML page (`/`), a JSON API endpoint with a URL-decoded query parameter
//! (`/api/echo?msg=hi`), and panic-free error handling under the strict workspace lints. Edit the
//! routes in `handle`, drop in your own logic, and replace `index.html`.
//!
//! The `wasip3` crate carries the `wasi:http@0.3.0` WIT, so there is no vendored `wit/` dir. To call
//! an external API, add an outbound `wasip3::http::client::send` call and list the host in the
//! Workload's `allowedHosts` (see `references/recipes.md` §4).

use wasip3::http::types::{ErrorCode, Fields, Request, Response};
use wasip3::http_compat::{http_from_wasi_request, BodyWriter};

struct Component;

wasip3::http::service::export!(Component);

impl wasip3::exports::http::handler::Guest for Component {
    async fn handle(request: Request) -> Result<Response, ErrorCode> {
        // Route on the request URI. This skeleton reads only the URI (path + query), never the
        // request body, so we take owned copies and drop the incoming request/body immediately.
        let request = http_from_wasi_request(request)?;
        let path = request.uri().path().to_string();
        let query = request.uri().query().unwrap_or("").to_string();
        drop(request);

        match path.as_str() {
            "/" => respond(200, "text/html; charset=utf-8", INDEX_HTML.as_bytes().to_vec()),
            "/api/echo" => echo(&query),
            _ => respond(404, "text/plain; charset=utf-8", b"not found\n".to_vec()),
        }
    }
}

/// `GET /api/echo?msg=<text>`: returns the message as JSON. Shows query parsing + JSON output.
fn echo(query: &str) -> Result<Response, ErrorCode> {
    let Some(msg) = query_param(query, "msg") else {
        let body = serde_json::json!({ "error": "missing ?msg= parameter" }).to_string();
        return respond(400, "application/json", body.into_bytes());
    };
    let body = serde_json::json!({ "message": msg, "length": msg.chars().count() }).to_string();
    respond(200, "application/json", body.into_bytes())
}

/// Build a complete p3 response. The body is a stream, so it is written from a spawned
/// component-model task after the response head is handed back to the host. Never panics.
fn respond(status: u16, content_type: &str, body: Vec<u8>) -> Result<Response, ErrorCode> {
    let headers = Fields::from_list(&[(
        "content-type".to_string(),
        content_type.as_bytes().to_vec(),
    )])
    .map_err(|err| ErrorCode::InternalError(Some(format!("invalid headers: {err}"))))?;

    let (mut writer, body_rx, result_rx) = BodyWriter::new();
    let (response, _transmit) = Response::new(headers, Some(body_rx), result_rx);
    response
        .set_status_code(status)
        .map_err(|()| ErrorCode::InternalError(Some("invalid status code".into())))?;

    wasip3::wit_bindgen::spawn_local(async move {
        let frame = http_body::Frame::data(bytes::Bytes::from(body));
        let _ = writer.send_frame(frame).await;
        drop(writer.stream_writer); // close the body stream; no trailers
        let _ = writer.result_writer.write(Ok(None)).await;
    });

    Ok(response)
}

/// Extract a URL-decoded query parameter value by key.
fn query_param(query: &str, key: &str) -> Option<String> {
    for pair in query.split('&') {
        let mut parts = pair.splitn(2, '=');
        let k = parts.next()?;
        if k == key {
            let raw = parts.next().unwrap_or("");
            return Some(
                urlencoding::decode(raw)
                    .map(|c| c.into_owned())
                    .unwrap_or_else(|_| raw.to_string()),
            );
        }
    }
    None
}

const INDEX_HTML: &str = include_str!("index.html");
