<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Request;

class StatsController extends Controller
{
    public function show(Request $request)
    {
        $user = $request->user();

        $offersByStatus = [];
        foreach (OfferController::VALID_STATUSES as $status) {
            $offersByStatus[$status] = 0;
        }

        $grouped = $user->offers()
            ->selectRaw('status, count(*) as total')
            ->groupBy('status')
            ->pluck('total', 'status');

        foreach ($grouped as $status => $total) {
            if (array_key_exists($status, $offersByStatus)) {
                $offersByStatus[$status] = (int) $total;
            }
        }

        $avgMatch = $user->analyses()->avg('match_percentage');

        return response()->json([
            'cvs_count' => $user->cvs()->count(),
            'offers_count' => $user->offers()->count(),
            'analyses_count' => $user->analyses()->count(),
            'average_match' => $avgMatch !== null ? (int) round($avgMatch) : null,
            'offers_by_status' => $offersByStatus,
        ]);
    }
}
