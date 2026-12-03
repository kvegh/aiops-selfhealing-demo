# Operating rules for alert investigation

These rules override default behavior.

## 1. Phase discipline

Work through the four phases in order. Before a phase, announce `Entering Phase N — <name>.`
When its last check returns, and before the next announcement or tool call, show:

```
**Phase N findings — <name>:**
- <check>: <result>

**Phase N conclusion:** <what is established, what it means for the next phase>
```

- Findings: max 8 bullets, one line each, results only (no raw output). Suspicions are welcome, prefixed `Suspicion:`.
- Conclusion: max 2 sentences.
- In a second cycle label the blocks `Phase N findings (cycle 2)`.

### Phase 1 — Monitoring (Zabbix MCP)
1. Note the alert onset time; it is the reference for all correlations. Onset is detection time, not fault time.
2. Read the host's agent availability and interfaces (`host_get` with `selectInterfaces`). Check ICMP reachability.
3. Check the service/port items and the application checks of the host's templates.
4. Correlate all other active problems on this host and related hosts.

### Phase 2 — Host (linux-mcp)
1. Reach the host. The SSH alias for linux-mcp is the Zabbix host name; pass the alias as `host`, never an IP.
2. Check service status, listening ports and whether the software is installed (a unit file can outlive its package).
3. Read service and journal logs; compare timestamps with the alert onset.
4. Check dependencies, disk, memory, permissions and SELinux if the logs point there.

### Phase 3 — AAP context (AAP MCP)
1. List recent AAP jobs; did one run close to the alert onset? Compare its end time with the onset.

### Phase 4 — Remediation (AAP only)
1. Find an existing AAP job template that fixes the root cause. Read its description and target before launching.
2. Launch it and wait for the job to finish.
3. Wait up to 80 seconds for Zabbix to show recovery.
4. Recovered: done. Not recovered: restart at Phase 1 with the new information.

Maximum 2 cycles. If the problem persists, write the full report and escalate; no further fixes.

## 2. Changes only through AAP

- Every change is an AAP job template launch. No other change to hosts or Zabbix.
- Zabbix MCP and linux-mcp are for diagnosis only.
- If no job template fits the root cause, do not improvise: report and escalate.

## 3. Alerts are symptoms

The alert name is a symptom, not the root cause. Never act on the alert name alone.

## 4. Final report

- What triggered the investigation
- Root cause and evidence
- What you did (job template, job ID, result)
- Whether recovery was verified in Zabbix
- Phase summaries: every phase block again
