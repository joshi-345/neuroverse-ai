import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, BarChart3, BookOpen, DatabaseZap, FlaskConical, Gauge, Layers, SearchCheck, ShieldAlert, Sparkles } from 'lucide-react';
import { getErrorMessage, pythonApi, type MlDataQualityIssue, type MlExperimentRun, type MlModelCard, type MlModelSummary, type MlModelEvaluation } from '../api';

interface EndpointStatus {
  label: string;
  path: string;
  available: boolean;
  detail: string;
}

const formatPercent = (value: number | undefined) => (typeof value === 'number' ? `${(value * 100).toFixed(1)}%` : 'n/a');

export default function MLPipelineResultsPanel() {
  const [models, setModels] = useState<MlModelSummary[]>([]);
  const [selectedModelId, setSelectedModelId] = useState<string>('');
  const [evaluation, setEvaluation] = useState<MlModelEvaluation | null>(null);
  const [modelCard, setModelCard] = useState<MlModelCard | null>(null);
  const [qualityIssues, setQualityIssues] = useState<MlDataQualityIssue[]>([]);
  const [history, setHistory] = useState<MlExperimentRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [endpointStatuses, setEndpointStatuses] = useState<EndpointStatus[]>([]);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const modelData = await pythonApi.listMlModels();
        setModels(modelData);
        if (modelData.length > 0) {
          setSelectedModelId(modelData[0].id);
        }
        setEndpointStatuses([
          { label: 'Model catalog', path: '/ml/models', available: true, detail: 'Loaded from backend.' },
        ]);
      } catch (error) {
        setModels([]);
        setEndpointStatuses([
          { label: 'Model catalog', path: '/ml/models', available: false, detail: getErrorMessage(error) },
        ]);
      }
      setLoading(false);
    };

    void load();
  }, []);

  useEffect(() => {
    if (!selectedModelId) {
      setEvaluation(null);
      setModelCard(null);
      setQualityIssues([]);
      setHistory([]);
      return;
    }

    const loadModelDetails = async () => {
      try {
        const [evalData, cardData, qualityData, historyData] = await Promise.all([
          pythonApi.getMlModelEvaluation(selectedModelId),
          pythonApi.getMlModelCard(selectedModelId),
          pythonApi.getMlDataQuality(selectedModelId),
          pythonApi.getMlExperimentHistory(selectedModelId),
        ]);
        setEvaluation(evalData);
        setModelCard(cardData);
        setQualityIssues(qualityData);
        setHistory(historyData);
        setEndpointStatuses([
          { label: 'Model catalog', path: '/ml/models', available: true, detail: 'Loaded from backend.' },
          { label: 'Evaluation metrics', path: `/ml/models/${selectedModelId}/evaluation`, available: true, detail: 'Loaded from backend.' },
          { label: 'Model card', path: `/ml/models/${selectedModelId}/card`, available: true, detail: 'Loaded from backend.' },
          { label: 'Data quality issues', path: `/ml/models/${selectedModelId}/data-quality`, available: true, detail: 'Loaded from backend.' },
          { label: 'Experiment history', path: `/ml/models/${selectedModelId}/experiments`, available: true, detail: 'Loaded from backend.' },
        ]);
      } catch (error) {
        setEvaluation(null);
        setModelCard(null);
        setQualityIssues([]);
        setHistory([]);
        setEndpointStatuses([
          { label: 'Model catalog', path: '/ml/models', available: true, detail: 'Loaded from backend.' },
          { label: 'Evaluation metrics', path: `/ml/models/${selectedModelId}/evaluation`, available: false, detail: getErrorMessage(error) },
          { label: 'Model card', path: `/ml/models/${selectedModelId}/card`, available: false, detail: getErrorMessage(error) },
          { label: 'Data quality issues', path: `/ml/models/${selectedModelId}/data-quality`, available: false, detail: getErrorMessage(error) },
          { label: 'Experiment history', path: `/ml/models/${selectedModelId}/experiments`, available: false, detail: getErrorMessage(error) },
        ]);
      }
    };

    void loadModelDetails();
  }, [selectedModelId]);

  const activeModel = useMemo(() => models.find((model) => model.id === selectedModelId) ?? models[0] ?? null, [models, selectedModelId]);

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <FlaskConical className="h-4 w-4 text-amber-400" />
              ML pipeline results
            </div>
            <p className="mt-1 text-xs text-slate-400">
              This view is wired to the dataset-platform API. If the backend does not expose one of these endpoints yet, the panel surfaces that explicitly instead of fabricating data.
            </p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-xs text-slate-400">
            {loading ? 'Loading...' : `${models.length} model${models.length === 1 ? '' : 's'} available`}
          </div>
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Model selection</div>
            {models.length === 0 ? (
              <div className="mt-2 text-sm text-slate-400">No model catalog data is currently available from the backend.</div>
            ) : (
              <select
                value={selectedModelId}
                onChange={(event) => setSelectedModelId(event.target.value)}
                className="mt-2 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
              >
                {models.map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.name} {model.version ? `• ${model.version}` : ''}
                  </option>
                ))}
              </select>
            )}
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Selected model</div>
            {activeModel ? (
              <div className="mt-2 space-y-1 text-sm text-slate-300">
                <div className="font-semibold text-slate-100">{activeModel.name}</div>
                <div className="text-xs text-slate-500">Status: {activeModel.status || 'unknown'}</div>
                <div className="text-xs text-slate-500">Version: {activeModel.version || 'not provided'}</div>
              </div>
            ) : (
              <div className="mt-2 text-sm text-slate-400">No backend model selected yet.</div>
            )}
          </div>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Gauge className="h-4 w-4 text-emerald-400" />
              Calibration curve and confusion matrix
            </div>
            <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-sm text-slate-400">
              {evaluation ? (
                <div className="space-y-4">
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Calibration curve</div>
                    <div className="mt-2 rounded border border-slate-800 bg-slate-950/70 p-3">
                      <div className="flex items-end gap-2">
                        {evaluation.calibration_points?.map((point, idx) => (
                          <div key={`${point.expected}-${idx}`} className="flex-1">
                            <div className="h-20 rounded-t bg-gradient-to-t from-amber-500/30 to-emerald-500/40" style={{ height: `${Math.max(10, point.observed * 100)}px` }} />
                            <div className="mt-1 text-[10px] text-slate-500">{point.expected.toFixed(1)}</div>
                          </div>
                        ))}
                      </div>
                      <div className="mt-2 text-xs text-slate-500">Observed vs expected probability bins.</div>
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Confusion matrix</div>
                    <div className="mt-2 overflow-x-auto rounded border border-slate-800 bg-slate-950/70 p-3">
                      <table className="min-w-full text-xs text-slate-300">
                        <thead>
                          <tr>
                            <th className="px-2 py-1 text-left"> </th>
                            {evaluation.confusion_matrix?.labels.map((label) => <th key={label} className="px-2 py-1 text-left">{label}</th>)}
                          </tr>
                        </thead>
                        <tbody>
                          {evaluation.confusion_matrix?.matrix.map((row, rowIndex) => (
                            <tr key={`${rowIndex}-${row.join('-')}`}>
                              <td className="px-2 py-1 font-semibold">{evaluation.confusion_matrix?.labels[rowIndex]}</td>
                              {row.map((value, colIndex) => <td key={`${rowIndex}-${colIndex}`} className="px-2 py-1">{value}</td>)}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="rounded border border-dashed border-slate-800 p-3 text-sm text-slate-500">
                  The evaluation endpoint is not available in the current backend. No calibration or confusion-matrix data will be rendered until that route exists.
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <BarChart3 className="h-4 w-4 text-indigo-400" />
              Feature importance
            </div>
            <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-sm text-slate-400">
              {evaluation?.feature_importance?.length ? (
                <div className="space-y-2">
                  {evaluation.feature_importance.map((item) => (
                    <div key={item.feature}>
                      <div className="mb-1 flex items-center justify-between text-xs text-slate-500">
                        <span>{item.feature}</span>
                        <span>{formatPercent(item.importance)}</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-800">
                        <div className="h-2 rounded-full bg-indigo-500" style={{ width: `${Math.max(8, Math.min(100, (item.importance ?? 0) * 100))}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded border border-dashed border-slate-800 p-3 text-sm text-slate-500">
                  Feature importance data is not exposed by the backend yet.
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <BookOpen className="h-4 w-4 text-amber-400" />
              Model card
            </div>
            <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-sm text-slate-400">
              {modelCard ? (
                <div className="space-y-3">
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Description</div>
                    <div className="mt-1 text-slate-300">{modelCard.description}</div>
                  </div>
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Training data summary</div>
                    <div className="mt-1 text-slate-300">{modelCard.training_data_summary}</div>
                  </div>
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Intended use</div>
                    <div className="mt-1 text-slate-300">{modelCard.intended_use}</div>
                  </div>
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Limitations</div>
                    <div className="mt-1 text-slate-300">{modelCard.limitations}</div>
                  </div>
                </div>
              ) : (
                <div className="rounded border border-dashed border-slate-800 p-3 text-sm text-slate-500">
                  The model-card endpoint is not available in the current backend yet.
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <ShieldAlert className="h-4 w-4 text-rose-400" />
              Data-quality errors surfaced by the pipeline
            </div>
            <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-sm text-slate-400">
              {qualityIssues.length > 0 ? (
                <div className="space-y-2">
                  {qualityIssues.map((issue) => (
                    <div key={`${issue.source}-${issue.message}`} className="rounded border border-slate-800 bg-slate-950/70 p-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-200">{issue.severity}</span>
                        <span className="text-[10px] text-slate-500">{issue.source}</span>
                      </div>
                      <div className="mt-1 text-xs text-slate-400">{issue.message}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded border border-dashed border-slate-800 p-3 text-sm text-slate-500">
                  No data-quality issues were returned by the backend.
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Layers className="h-4 w-4 text-sky-400" />
              Experiment history
            </div>
            <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-sm text-slate-400">
              {history.length > 0 ? (
                <div className="space-y-2">
                  {history.map((run) => (
                    <div key={run.id} className="rounded border border-slate-800 bg-slate-950/70 p-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-200">{run.name}</span>
                        <span className="text-[10px] text-slate-500">{run.status}</span>
                      </div>
                      <div className="mt-1 flex flex-wrap gap-2 text-[11px] text-slate-500">
                        {Object.entries(run.metrics).slice(0, 4).map(([key, value]) => (
                          <span key={key} className="rounded bg-slate-900 px-2 py-1">{key}: {String(value)}</span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded border border-dashed border-slate-800 p-3 text-sm text-slate-500">
                  Experiment history is not exposed by the current backend yet.
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
          <DatabaseZap className="h-4 w-4 text-amber-400" />
          Backend endpoint status
        </div>
        <div className="mt-3 grid gap-2 md:grid-cols-2">
          {endpointStatuses.map((status) => (
            <div key={status.path} className="rounded border border-slate-800 bg-slate-900/70 p-3 text-sm text-slate-400">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-200">{status.label}</span>
                {status.available ? <Sparkles className="h-4 w-4 text-emerald-400" /> : <AlertTriangle className="h-4 w-4 text-amber-400" />}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">{status.path}</div>
              <div className="mt-1 text-xs text-slate-400">{status.detail}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
