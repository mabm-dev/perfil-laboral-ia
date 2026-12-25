<?php

namespace Database\Seeders;

use App\Models\Analysis;
use App\Models\Cv;
use App\Models\Offer;
use App\Models\User;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;

class DemoSeeder extends Seeder
{
    public function run(): void
    {
        $user = User::firstOrCreate(
            ['email' => 'demo@perfillaboralia.local'],
            [
                'name' => 'Usuario Demo',
                'password' => Hash::make('12345678'),
            ]
        );

        $cv = Cv::firstOrCreate(
            [
                'user_id' => $user->id,
                'original_name' => 'CV_Demo_FullStack.pdf',
            ],
            [
                'path' => 'cvs/demo-fullstack.pdf',
                'extracted_text' => 'Desarrollador Full Stack con experiencia en PHP, Laravel, JavaScript, React, SQL, PostgreSQL, Git, GitHub, API REST, Python y FastAPI. Trabajo en equipo con metodologias Agile y Scrum.',
            ]
        );

        $offersData = [
            [
                'title' => 'Desarrollador Full Stack Laravel + React',
                'company' => 'Norte Digital',
                'description' => 'Buscamos perfil con experiencia en PHP, Laravel, React, PostgreSQL, API REST, Docker y Redis para evolucionar nuestra plataforma web.',
                'status' => 'interview',
                'notes' => 'Entrevista tecnica programada esta semana.',
            ],
            [
                'title' => 'Backend Developer Python / FastAPI',
                'company' => 'DatosLab',
                'description' => 'Proyecto de APIs de analisis de datos con Python, FastAPI, PostgreSQL, Docker, Kubernetes y CI/CD.',
                'status' => 'applied',
                'notes' => 'Candidatura enviada desde la web de empleo.',
            ],
            [
                'title' => 'Desarrollador Web Junior',
                'company' => 'Estudio Web Sur',
                'description' => 'Mantenimiento y nuevas funcionalidades con PHP, Laravel, JavaScript, HTML, CSS, Git y SQL.',
                'status' => 'offer',
                'notes' => 'Recibida propuesta inicial para revisar condiciones.',
            ],
            [
                'title' => 'Frontend React Developer',
                'company' => 'CloudApp',
                'description' => 'Desarrollo de interfaces con React, TypeScript, Tailwind CSS, Testing y consumo de API REST.',
                'status' => 'saved',
                'notes' => 'Revisar requisitos de TypeScript antes de postular.',
            ],
        ];

        $offers = [];
        foreach ($offersData as $data) {
            $offers[] = Offer::firstOrCreate(
                [
                    'user_id' => $user->id,
                    'title' => $data['title'],
                    'company' => $data['company'],
                ],
                [
                    'description' => $data['description'],
                    'status' => $data['status'],
                    'notes' => $data['notes'],
                ]
            );
        }

        Analysis::firstOrCreate(
            [
                'user_id' => $user->id,
                'cv_id' => $cv->id,
                'offer_id' => $offers[0]->id,
            ],
            [
                'match_percentage' => 71,
                'detected_skills' => ['PHP', 'Laravel', 'React', 'PostgreSQL', 'API REST'],
                'missing_skills' => ['Docker', 'Redis'],
                'recommendations' => implode("\n", [
                    'Anade ejemplos concretos con Docker y Redis si los has usado en proyectos personales.',
                    'Destaca resultados medibles en tus desarrollos con Laravel y React.',
                    'Adapta el resumen inicial a los requisitos clave de la oferta.',
                ]),
                'status' => 'completed',
            ]
        );

        Analysis::firstOrCreate(
            [
                'user_id' => $user->id,
                'cv_id' => $cv->id,
                'offer_id' => $offers[2]->id,
            ],
            [
                'match_percentage' => 71,
                'detected_skills' => ['PHP', 'Laravel', 'JavaScript', 'Git', 'SQL'],
                'missing_skills' => ['HTML', 'CSS'],
                'recommendations' => implode("\n", [
                    'Menciona de forma explicita HTML y CSS en tu lista de tecnologias.',
                    'Incluye un enlace a tus proyectos publicados o repositorio GitHub.',
                ]),
                'status' => 'completed',
            ]
        );
    }
}
