import type { Assessment } from '../lib/types'
import { dateTime } from '../lib/format'
import { triggerLabel } from '../lib/status'

function Row({ svc, children }: { svc: string; children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-1 gap-0.5 border-b border-ink/8 py-2.5 text-sm last:border-0 sm:grid-cols-[150px_1fr] sm:gap-3">
      <dt className="font-semibold">{svc}</dt><dd className="min-w-0 break-words text-slate-ink">{children}</dd>
    </div>
  )
}

export default function AwsTrace({ a }: { a?: Assessment }) {
  if (!a) return <p className="text-sm text-slate-ink">No assessment yet.</p>
  const t = a.trace
  return (
    <dl className="rounded-2xl bg-white px-4">
      <Row svc="Trigger">{triggerLabel(t.trigger)} at {dateTime(a.at)}</Row>
      {t.scheduleName && <Row svc="EventBridge Scheduler">Schedule <code>{t.scheduleName}</code> in group <code>dawnready</code> (Asia/Kolkata, deletes itself after running)</Row>}
      <Row svc="AWS Lambda">Function <code>{t.function ?? 'dawnready-assess'}</code>{t.lambdaRequestId && <>, request <code>{t.lambdaRequestId}</code></>}</Row>
      <Row svc="Open-Meteo">Weather + air quality fetched in {t.openMeteoMs} ms (parallel)</Row>
      {t.ground && <Row svc="S3 + Rekognition">Photo <code>{t.ground.s3Key}</code> analysed with DetectLabels and DetectText</Row>}
      <Row svc="Rules engine">{a.ruleTrace.length} rules evaluated, {a.ruleTrace.filter(r => r.effect !== 'PASS' && r.effect !== 'INFO').length} fired → {a.decision}</Row>
      <Row svc="Amazon Bedrock">
        {t.bedrock?.source === 'bedrock' ? <>Explanation by <code>{t.bedrock.modelId}</code> in {t.bedrock.latencyMs} ms, validated against the rules decision</>
          : t.bedrock?.rejected ? <>Model output rejected by the validator ({t.bedrock.rejected.join('; ')}); template used</>
          : <>Model access pending for this AWS account, so the deterministic template wrote this explanation. The validator and fallback path are the same ones that guard live model output.</>}
      </Row>
      <Row svc="DynamoDB">Assessment <code>{a.assessmentId}</code> appended to history; Events stream drives notifications</Row>
      {t.followupSchedule && <Row svc="Follow-up">Auto-recheck scheduled <code>{t.followupSchedule.name}</code></Row>}
    </dl>
  )
}
