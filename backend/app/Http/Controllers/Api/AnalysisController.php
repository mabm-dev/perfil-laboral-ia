<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\Analysis;
use App\Models\Cv;
use App\Models\Offer;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;

class AnalysisController extends Controller
{
    public function index(Request $request)
    {
        return $request->user()
            ->analyses()
            ->with(['cv:id,original_name', 'offer:id,title,company'])
            ->latest()
            ->get();
    }

    public function store(Request $request)
    {
        $validated = $request->validate([
            'cv_id' => ['required', 'integer', 'exists:cvs,id'],
            'offer_id' => ['required', 'integer', 'exists:offers,id'],
        ]);

        $cv = Cv::findOrFail($validated['cv_id']);
        $offer = Offer::findOrFail($validated['offer_id']);

        abort_if($cv->user_id !== $request->user()->id, 403);
        abort_if($offer->user_id !== $request->user()->id, 403);

        $baseUrl = rtrim((string) config('services.ai_service.url'), '/');

        try {
            if (! $cv->extracted_text) {
                if (! Storage::exists($cv->path)) {
                    return response()->json([
                        'message' => 'No se encontró el archivo PDF del CV en el servidor.',
                    ], 404);
                }

                $extractResponse = Http::timeout(20)
                    ->attach('file', Storage::get($cv->path), $cv->original_name ?: 'cv.pdf')
                    ->post($baseUrl . '/extract-text');

                if (! $extractResponse->successful()) {
                    return response()->json([
                        'message' => $extractResponse->json('detail') ?? 'No se pudo extraer el texto del PDF.',
                    ], 502);
                }

                $cv->update([
                    'extracted_text' => (string) $extractResponse->json('text', ''),
                ]);
            }

            $analyzeResponse = Http::timeout(20)->post($baseUrl . '/analyze', [
                'cv_text' => (string) $cv->extracted_text,
                'offer_text' => $offer->title . "\n" . $offer->description,
            ]);

            if (! $analyzeResponse->successful()) {
                return response()->json([
                    'message' => $analyzeResponse->json('detail') ?? 'Error al analizar la compatibilidad.',
                ], 502);
            }
        } catch (ConnectionException) {
            return response()->json([
                'message' => 'No se puede conectar con el servicio de análisis.',
            ], 502);
        }

        $result = $analyzeResponse->json();
        $recommendations = $result['recommendations'] ?? [];

        $analysis = $request->user()->analyses()->create([
            'cv_id' => $cv->id,
            'offer_id' => $offer->id,
            'match_percentage' => $result['match_percentage'] ?? 0,
            'detected_skills' => $result['detected_skills'] ?? [],
            'missing_skills' => $result['missing_skills'] ?? [],
            'recommendations' => is_array($recommendations) ? implode("\n", $recommendations) : (string) $recommendations,
            'recommendation_source' => $result['recommendation_source'] ?? 'rules',
            'status' => 'completed',
        ]);

        return response()->json(
            $analysis->load(['cv:id,original_name', 'offer:id,title,company']),
            201
        );
    }

    public function show(Request $request, Analysis $analysis)
    {
        abort_if($analysis->user_id !== $request->user()->id, 403);

        return $analysis->load(['cv:id,original_name', 'offer:id,title,company']);
    }

    public function destroy(Request $request, Analysis $analysis)
    {
        abort_if($analysis->user_id !== $request->user()->id, 403);

        $analysis->delete();

        return response()->noContent();
    }

    public function generateDocument(Request $request, Analysis $analysis)
    {
        abort_if($analysis->user_id !== $request->user()->id, 403);

        $validated = $request->validate([
            'type' => ['required', 'string', 'in:summary,cover_letter,interview_prep'],
        ]);

        $analysis->loadMissing(['cv', 'offer']);
        $baseUrl = rtrim((string) config('services.ai_service.url'), '/');

        try {
            $response = Http::timeout(35)->post($baseUrl . '/generate-document', [
                'doc_type' => $validated['type'],
                'cv_text' => (string) ($analysis->cv->extracted_text ?? ''),
                'offer_text' => (string) ($analysis->offer->description ?? ''),
                'offer_title' => (string) ($analysis->offer->title ?? ''),
                'company' => (string) ($analysis->offer->company ?? ''),
                'detected_skills' => $analysis->detected_skills ?? [],
                'missing_skills' => $analysis->missing_skills ?? [],
            ]);

            if (! $response->successful()) {
                return response()->json([
                    'message' => $response->json('detail') ?? 'No se pudo generar el documento.',
                ], 502);
            }

            $data = $response->json();
            $content = (string) ($data['content'] ?? '');

            if ($validated['type'] === 'summary') {
                $analysis->update(['summary_text' => $content]);
            } elseif ($validated['type'] === 'interview_prep') {
                $analysis->update(['interview_prep_text' => $content]);
            } else {
                $analysis->update(['cover_letter_text' => $content]);
            }

            return response()->json($data);
        } catch (ConnectionException) {
            return response()->json([
                'message' => 'No se puede conectar con el servicio de análisis.',
            ], 502);
        }
    }

    public function compare(Request $request)
    {
        $validated = $request->validate([
            'offer_id' => ['required', 'integer', 'exists:offers,id'],
        ]);

        $offer = Offer::findOrFail($validated['offer_id']);
        abort_if($offer->user_id !== $request->user()->id, 403);

        $cvs = $request->user()->cvs()->latest()->get();
        if ($cvs->isEmpty()) {
            return response()->json([
                'message' => 'Sube al menos un CV para comparar.',
            ], 422);
        }

        $baseUrl = rtrim((string) config('services.ai_service.url'), '/');
        $ranking = [];

        try {
            foreach ($cvs as $cv) {
                if (! $cv->extracted_text) {
                    if (! Storage::exists($cv->path)) {
                        continue;
                    }

                    $extractResponse = Http::timeout(20)
                        ->attach('file', Storage::get($cv->path), $cv->original_name ?: 'cv.pdf')
                        ->post($baseUrl . '/extract-text');

                    if (! $extractResponse->successful()) {
                        continue;
                    }

                    $cv->update([
                        'extracted_text' => (string) $extractResponse->json('text', ''),
                    ]);
                }

                $analyzeResponse = Http::timeout(20)->post($baseUrl . '/analyze', [
                    'cv_text' => (string) $cv->extracted_text,
                    'offer_text' => $offer->title . "\n" . $offer->description,
                    'use_ai' => false,
                ]);

                if (! $analyzeResponse->successful()) {
                    continue;
                }

                $result = $analyzeResponse->json();
                $ranking[] = [
                    'cv_id' => $cv->id,
                    'original_name' => $cv->original_name,
                    'match_percentage' => (int) ($result['match_percentage'] ?? 0),
                    'detected_skills' => $result['detected_skills'] ?? [],
                    'missing_skills' => $result['missing_skills'] ?? [],
                ];
            }
        } catch (ConnectionException) {
            return response()->json([
                'message' => 'No se puede conectar con el servicio de análisis.',
            ], 502);
        }

        usort($ranking, fn (array $a, array $b) => $b['match_percentage'] <=> $a['match_percentage']);

        return response()->json([
            'offer' => [
                'id' => $offer->id,
                'title' => $offer->title,
                'company' => $offer->company,
            ],
            'ranking' => $ranking,
        ]);
    }

    public function exportDocumentPdf(Request $request, Analysis $analysis, string $type)
    {
        abort_if($analysis->user_id !== $request->user()->id, 403);

        $map = [
            'summary' => ['field' => 'summary_text', 'title' => 'Resumen profesional', 'prefix' => 'resumen'],
            'cover_letter' => ['field' => 'cover_letter_text', 'title' => 'Carta de presentación', 'prefix' => 'carta'],
            'interview_prep' => ['field' => 'interview_prep_text', 'title' => 'Preguntas de entrevista', 'prefix' => 'entrevista'],
        ];

        abort_unless(array_key_exists($type, $map), 404);

        $meta = $map[$type];
        $content = (string) ($analysis->{$meta['field']} ?? '');
        if ($content === '') {
            return response()->json([
                'message' => 'Genera primero este documento antes de exportarlo a PDF.',
            ], 422);
        }

        $analysis->loadMissing('offer');
        $offerTitle = (string) ($analysis->offer->title ?? 'Oferta');
        $company = (string) ($analysis->offer->company ?? '');
        $subtitle = $company !== '' ? "{$offerTitle} — {$company}" : $offerTitle;
        $slug = trim((string) preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($offerTitle)), '-');
        $filename = "{$meta['prefix']}-" . ($slug !== '' ? $slug : $analysis->id) . '.pdf';

        $baseUrl = rtrim((string) config('services.ai_service.url'), '/');

        try {
            $response = Http::timeout(20)->post($baseUrl . '/export-pdf', [
                'title' => $meta['title'],
                'subtitle' => $subtitle,
                'content' => $content,
                'filename' => $filename,
            ]);

            if (! $response->successful()) {
                return response()->json([
                    'message' => 'No se pudo generar el archivo PDF.',
                ], 502);
            }

            return response($response->body(), 200, [
                'Content-Type' => 'application/pdf',
                'Content-Disposition' => 'attachment; filename="' . $filename . '"',
            ]);
        } catch (ConnectionException) {
            return response()->json([
                'message' => 'No se puede conectar con el servicio de análisis.',
            ], 502);
        }
    }
}
