<?php
use App\Http\Controllers\Api\AuthController;
use Illuminate\Support\Facades\Route;
use Illuminate\Http\Request;
use App\Http\Controllers\Api\AnalysisController;
use App\Http\Controllers\Api\OfferController;
use App\Http\Controllers\Api\CvController;
use App\Http\Controllers\Api\JobSearchController;
use App\Http\Controllers\Api\StatsController;

Route::prefix('v1')->group(function () {
    Route::post('register', [AuthController::class, 'register']);
    Route::post('login', [AuthController::class, 'login']);  
    Route::middleware('auth:sanctum')->get('/me', 
        function (Request $request) {
            return $request->user(); 
        });   
    Route::middleware('auth:sanctum')->get('/stats', [StatsController::class, 'show']);
    Route::middleware('auth:sanctum')->get('/ai-usage', [StatsController::class, 'aiUsage']);
    Route::middleware('auth:sanctum')->get('/job-search', [JobSearchController::class, 'index']);
    Route::middleware('auth:sanctum')->apiResource('offers', OfferController::class);
    Route::middleware('auth:sanctum')->apiResource('cvs', CvController::class)->except(['update']);    
    Route::middleware('auth:sanctum')->post('/analyses/compare', [AnalysisController::class, 'compare']);
    Route::middleware('auth:sanctum')->apiResource('analyses', AnalysisController::class)->except(['update']);
    Route::middleware('auth:sanctum')->post('/analyses/{analysis}/document', [AnalysisController::class, 'generateDocument']);
    Route::middleware('auth:sanctum')->get('/analyses/{analysis}/document/{type}/pdf', [AnalysisController::class, 'exportDocumentPdf']);
});
