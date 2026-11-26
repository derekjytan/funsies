"""Deterministic local PacketPost API for practice, no real shipping."""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs

BASE = '/api/v1/exercises/packetpost'
PACKAGES = [dict(id=f'pkg_{i:03}', description=name, weight_kg=weight)
            for i, (name, weight) in enumerate([
                ('Books', 1.2), ('Coffee beans', 0.8), ('Monitor', 5.4),
                ('Shoes', 1.1), ('Headphones', 0.35), ('Desk lamp', 2.3),
                ('Notebook', 0.2)], 1)]
BY_ID = {p['id']: p for p in PACKAGES}
PAGES = {None: (0, 'page_b'), 'page_b': (3, 'page_c'), 'page_c': (6, None)}
LABELS = {}
SHIPPED = set()
SHIPMENTS = {}
CONFIRMATION_REQUIRED = {'pkg_002', 'pkg_006'}


def shipping_info(pkg_id):
    n = int(pkg_id.split('_')[-1])
    return dict(carrier=['UPS', 'FedEx', 'USPS'][(n-1)%3], shipping_cost_cents=400+150*n)


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, obj):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def error(self, status, message, **extra):
        self.respond(status, dict(message=message, **extra))

    def route(self):
        if self.headers.get('Authorization') != 'Bearer practice-token':
            self.error(401, 'Use Authorization: Bearer practice-token'); return None
        url = urlsplit(self.path)
        if not url.path.startswith(BASE+'/'):
            self.error(404, 'Unknown endpoint'); return None
        return url.path[len(BASE)+1:].strip('/').split('/'), parse_qs(url.query, keep_blank_values=True)

    def do_GET(self):
        route = self.route()
        if route is None: return
        parts, query = route
        if parts == ['packages']:
            cursor = query.get('cursor', [None])[0]
            if cursor not in PAGES: return self.error(400, 'Invalid cursor; use next_cursor from the previous page')
            start, next_cursor = PAGES[cursor]
            return self.respond(200, dict(packages=PACKAGES[start:start+3], next_cursor=next_cursor, total_count=len(PACKAGES)))
        if len(parts)==3 and parts[0]=='packages' and parts[1] in BY_ID:
            pkg_id = parts[1]
            suffix = pkg_id.split('_')[-1]
            if parts[2]=='shipping':
                return self.respond(200, dict(shipping_id='shipping_'+suffix, **shipping_info(pkg_id)))
            if parts[2]=='confirmation':
                return self.respond(200, dict(confirmation_token='confirm_'+suffix))
        self.error(404, 'Unknown resource')

    def do_POST(self):
        route = self.route()
        if route is None: return
        parts, _ = route
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            if not isinstance(body, dict): raise ValueError()
        except (ValueError, TypeError): return self.error(400, 'Expected a JSON object')
        if len(parts)==3 and parts[0]=='packages' and parts[2]=='label':
            pkg_id = parts[1]
            if pkg_id not in BY_ID: return self.error(404, 'Unknown package')
            label = LABELS.setdefault(pkg_id, dict(shipping_label_id='label_'+pkg_id.split('_')[-1], **shipping_info(pkg_id)))
            return self.respond(200, label)
        if parts==['batch','ship']:
            records = body.get('packages')
            if not isinstance(records, list) or not records: return self.error(400, 'Provide a nonempty packages list')
            seen = set()
            for item in records:
                if not isinstance(item, dict): return self.error(400, 'Each package must be an object')
                pkg_id = item.get('id')
                if not isinstance(pkg_id, str) or pkg_id not in BY_ID: return self.error(404, 'Unknown package ID')
                if pkg_id in seen: return self.error(400, 'Duplicate package ID')
                if pkg_id not in LABELS or item.get('shipping_label_id')!=LABELS[pkg_id]['shipping_label_id']:
                    return self.error(409, 'Create a valid matching shipping label first')
                seen.add(pkg_id)
            SHIPPED.update(seen)
            return self.respond(200, dict(shipped_count=len(seen), packages=[item['id'] for item in records]))
        if parts==['shipments']:
            pkg_id = body.get('package_id')
            if not isinstance(pkg_id,str) or pkg_id not in BY_ID: return self.error(404, 'Unknown package')
            suffix = pkg_id.split('_')[-1]
            if body.get('shipping_id')!='shipping_'+suffix: return self.error(400, 'Invalid shipping_id; fetch shipping information first')
            if pkg_id in CONFIRMATION_REQUIRED and body.get('confirmation_token')!='confirm_'+suffix:
                path = '/packages/'+pkg_id+'/confirmation'
                return self.error(409, f'GET {path} (relative to API base), then add confirmation_token from its response to your original JSON and retry POST /shipments.', recovery_path=path, required_field='confirmation_token')
            shipment = SHIPMENTS.setdefault(pkg_id, dict(shipment_id='shipment_'+suffix, package_id=pkg_id))
            return self.respond(201, shipment)
        self.error(404, 'Unknown endpoint')


if __name__=='__main__':
    port = int(sys.argv[1]) if len(sys.argv)>1 else 12113
    print(f'PacketPost mock: http://127.0.0.1:{port}{BASE}', flush=True)
    HTTPServer(('127.0.0.1', port), Handler).serve_forever()
