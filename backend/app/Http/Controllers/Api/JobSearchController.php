<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Http;

class JobSearchController extends Controller
{
    private const ARBEITNOW_URL = 'https://www.arbeitnow.com/api/job-board-api';
    private const REMOTIVE_URL = 'https://remotive.com/api/remote-jobs';

    public function index(Request $request)
    {
        $query = mb_strtolower(trim((string) $request->query('q', '')));
        $sourceFilter = mb_strtolower(trim((string) $request->query('source', 'all')));

        if (! in_array($sourceFilter, ['all', 'arbeitnow', 'remotive'], true)) {
            $sourceFilter = 'all';
        }

        $combined = [];
        $sourcesUsed = [];
        $failed = 0;

        if (in_array($sourceFilter, ['all', 'arbeitnow'], true)) {
            $arbeitnowJobs = $this->fetchArbeitnow();
            if ($arbeitnowJobs === null) {
                $failed++;
            } else {
                $sourcesUsed[] = 'Arbeitnow';
                $combined = array_merge($combined, $arbeitnowJobs);
            }
        }

        if (in_array($sourceFilter, ['all', 'remotive'], true)) {
            $remotiveJobs = $this->fetchRemotive();
            if ($remotiveJobs === null) {
                $failed++;
            } else {
                $sourcesUsed[] = 'Remotive';
                $combined = array_merge($combined, $remotiveJobs);
            }
        }

        if (empty($sourcesUsed) && $failed > 0) {
            return response()->json([
                'message' => 'No se pudo conectar con las fuentes de ofertas ahora mismo.',
            ], 502);
        }

        $results = [];
        foreach ($combined as $job) {
            if ($query !== '') {
                $haystack = mb_strtolower(
                    $job['title'] . ' ' . $job['company'] . ' ' . $job['description'] . ' ' . $job['location']
                );
                if (! str_contains($haystack, $query)) {
                    continue;
                }
            }

            $results[] = $job;
            if (count($results) >= 16) {
                break;
            }
        }

        return response()->json([
            'source' => implode(' + ', $sourcesUsed) ?: 'Arbeitnow',
            'sources' => $sourcesUsed,
            'results' => $results,
        ]);
    }

    private function fetchArbeitnow(): ?array
    {
        try {
            $jobs = Cache::remember('arbeitnow_jobs_feed', now()->addMinutes(10), function () {
                $response = Http::timeout(10)->acceptJson()->get(self::ARBEITNOW_URL);
                if (! $response->successful()) {
                    return [];
                }

                return $response->json('data', []);
            });
        } catch (ConnectionException) {
            return null;
        }

        $normalized = [];
        foreach ($jobs as $job) {
            $title = (string) ($job['title'] ?? '');
            $url = (string) ($job['url'] ?? '');
            $plainDescription = $this->cleanText((string) ($job['description'] ?? ''));

            $normalized[] = [
                'id' => 'arbeitnow-' . ($job['slug'] ?? md5($url . $title)),
                'title' => $title,
                'company' => (string) ($job['company_name'] ?? ''),
                'location' => (string) ($job['location'] ?? ''),
                'remote' => (bool) ($job['remote'] ?? false),
                'url' => $url,
                'source' => 'Arbeitnow',
                'description' => mb_substr($plainDescription, 0, 2000),
            ];
        }

        return $normalized;
    }

    private function fetchRemotive(): ?array
    {
        try {
            $jobs = Cache::remember('remotive_jobs_feed', now()->addMinutes(10), function () {
                $response = Http::timeout(10)->acceptJson()->get(self::REMOTIVE_URL, [
                    'limit' => 50,
                ]);
                if (! $response->successful()) {
                    return [];
                }

                return $response->json('jobs', []);
            });
        } catch (ConnectionException) {
            return null;
        }

        $normalized = [];
        foreach ($jobs as $job) {
            $title = (string) ($job['title'] ?? '');
            $url = (string) ($job['url'] ?? '');
            $plainDescription = $this->cleanText((string) ($job['description'] ?? ''));

            $normalized[] = [
                'id' => 'remotive-' . ($job['id'] ?? md5($url . $title)),
                'title' => $title,
                'company' => (string) ($job['company_name'] ?? ''),
                'location' => (string) ($job['candidate_required_location'] ?? 'Remoto'),
                'remote' => true,
                'url' => $url,
                'source' => 'Remotive',
                'description' => mb_substr($plainDescription, 0, 2000),
            ];
        }

        return $normalized;
    }

    private function cleanText(string $raw): string
    {
        return trim(preg_replace('/\s+/', ' ', html_entity_decode(strip_tags($raw))));
    }
}
