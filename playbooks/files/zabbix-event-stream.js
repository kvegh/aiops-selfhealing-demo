// Zabbix webhook: posts one problem/recovery event to an AAP Event Stream.
// Credentials go only into the Authorization header, never into the payload.
// The shipped media type lacks this authenticated-header behavior.
// Justification: ../../README.md#architecture.
var parameters = JSON.parse(value);
var request = new HttpRequest();
request.addHeader('Authorization: Basic ' + btoa(parameters.username + ':' + parameters.password));
request.addHeader('Content-Type: application/json');
var payload = {
    event_id: parameters.event_id,
    event_name: parameters.event_name,
    event_value: Number(parameters.event_value),
    trigger_id: parameters.trigger_id,
    host_host: parameters.host_host,
    monitoring_source: 'Zabbix'
};
request.post(parameters.endpoint, JSON.stringify(payload));
var status = request.getStatus();
if (status < 200 || status >= 300) {
    throw 'Event stream rejected delivery with HTTP status ' + status;
}
return 'Delivered to the AAP event stream';
