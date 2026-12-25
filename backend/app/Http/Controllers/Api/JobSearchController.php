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

    public function index(Request $request)
    {
        $query = mb_strtolower(trim((string) $request->query('q', '')));

        try {
            $jobs = Cache::remember('arbeitnow_jobs_feed', now()->addMinutes(10), function () {
                $response = Http::timeout(10)
                    ->acceptJson()
                    ->get(self::ARBEITNOW_URL);

                if (! $response->successful()) {
                    return [];
                }

                return $response->json('data', []);
            });
        } catch (ConnectionException) {
            return response()->json([
                'message' => 'No se pudo conectar con Arbeitnow ahora mismo.',
            ], 502);
        }

        $results = [];
        foreach ($jobs as $job) {
            $title = (string) ($job['title'] ?? '');
            $company = (string) ($job['company_name'] ?? '');
            $rawDescription = (string) ($job['description'] ?? '');
            $plainDescription = trim(preg_replace('/\s+/', ' ', html_entity_decode(strip_tags($rawDescription))));
            $location = (string) ($job['location'] ?? '');
            $url = (string) ($job['url'] ?? '');

            if ($query !== '') {
                $haystack = mb_strtolower($title . ' ' . $company . ' ' . $plainDescription . ' ' . $location);
                if (! str_contains($haystack, $query)) {
                    continue;
                }
            }

            $results[] = [
                'id' => (string) ($job['slug'] ?? md5($url . $title)),
                'title' => $title,
                'company' => $company,
                'location' => $location,
                'remote' => (bool) ($job['remote'] ?? false),
                'url' => $url,
                'source' => 'Arbeitnow',
                'description' => mb_substr($plainDescription, 0, 2000),
            ];

            if (count($results) >= 12) {
                break;
            }
        }

        return response()->json([
            'source' => 'Arbeitnow',
            'results' => $results,
        ]);
    }
}
