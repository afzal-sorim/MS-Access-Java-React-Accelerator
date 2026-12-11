"""Generates Angular API services, authentication service, and interceptors."""
from __future__ import annotations

from typing import List


def _to_api_resource(table_name: str) -> str:
    import re
    name = re.sub(r"(?<!^)(?=[A-Z])", "-", str(table_name)).lower().replace("_", "-")
    return name


def generate_angular_service(tables: List[str]) -> str:
    """Generate Angular `api.service.ts` with HttpClient, error handling, and CRUD methods."""
    methods = []
    for t in tables:
        clean_name = "".join(c for c in t if c.isalnum())
        lower_name = _to_api_resource(t)
        methods.append(f"""
  get{clean_name}s(): Observable<any[]> {{
    return this.http.get<any[]>(`${{this.baseUrl}}/{lower_name}`).pipe(
      catchError(this.handleError<any[]>('get{clean_name}s', []))
    );
  }}

  get{clean_name}ById(id: any): Observable<any> {{
    return this.http.get<any>(`${{this.baseUrl}}/{lower_name}/${{id}}`).pipe(
      catchError(this.handleError<any>('get{clean_name}ById'))
    );
  }}

  create{clean_name}(data: any): Observable<any> {{
    return this.http.post<any>(`${{this.baseUrl}}/{lower_name}`, data).pipe(
      catchError(this.handleError<any>('create{clean_name}'))
    );
  }}

  update{clean_name}(id: any, data: any): Observable<any> {{
    return this.http.put<any>(`${{this.baseUrl}}/{lower_name}/${{id}}`, data).pipe(
      catchError(this.handleError<any>('update{clean_name}'))
    );
  }}

  delete{clean_name}(id: any): Observable<any> {{
    return this.http.delete<any>(`${{this.baseUrl}}/{lower_name}/${{id}}`).pipe(
      catchError(this.handleError<any>('delete{clean_name}'))
    );
  }}""")

    methods_str = "\n".join(methods)

    return f"""import {{ Injectable }} from '@angular/core';
import {{ HttpClient, HttpErrorResponse }} from '@angular/common/http';
import {{ Observable, throwError }} from 'rxjs';
import {{ catchError }} from 'rxjs/operators';
import {{ environment }} from '../../../environments/environment';

@Injectable({{
  providedIn: 'root'
}})
export class ApiService {{
  private baseUrl = environment.apiUrl;

  constructor(private http: HttpClient) {{}}

  getDashboardStats(): Observable<any> {{
    return this.http.get(`${{this.baseUrl}}/dashboard/stats`).pipe(
      catchError(this.handleError('getDashboardStats', {{ totalTables: 0, totalForms: 0, totalReports: 0 }}))
    );
  }}

  private toApiResource(tableName: string): string {{
    return tableName.replace(/([a-z0-9])([A-Z])/g, '$1-$2').replace(/_/g, '-').toLowerCase();
  }}

  getTableData(tableName: string): Observable<any[]> {{
    return this.http.get<any[]>(`${{this.baseUrl}}/` + this.toApiResource(tableName)).pipe(
      catchError(this.handleError<any[]>('getTableData', []))
    );
  }}

  createRecord(entityName: string, data: any): Observable<any> {{
    return this.http.post<any>(`${{this.baseUrl}}/` + this.toApiResource(entityName), data).pipe(
      catchError(this.handleError<any>('createRecord'))
    );
  }}

  updateRecord(entityName: string, id: any, data: any): Observable<any> {{
    return this.http.put<any>(`${{this.baseUrl}}/` + this.toApiResource(entityName) + '/' + id, data).pipe(
      catchError(this.handleError<any>('updateRecord'))
    );
  }}

  deleteRecord(entityName: string, id: any): Observable<any> {{
    return this.http.delete<any>(`${{this.baseUrl}}/` + this.toApiResource(entityName) + '/' + id).pipe(
      catchError(this.handleError<any>('deleteRecord'))
    );
  }}
{methods_str}

  private handleError<T>(operation = 'operation', result?: T) {{
    return (error: HttpErrorResponse): Observable<T> => {{
      console.error(`${{operation}} failed: ${{error.message}}`);
      return throwError(() => new Error(error.message || 'Backend API error occurred'));
    }};
  }}
}}
"""


def generate_auth_service() -> str:
    """Generate authentication service (`auth.service.ts`)."""
    return """import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { BehaviorSubject, Observable, tap } from 'rxjs';
import { environment } from '../../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private baseUrl = environment.apiUrl + '/auth';
  private currentUserSubject = new BehaviorSubject<any>(null);
  public currentUser$ = this.currentUserSubject.asObservable();

  constructor(private http: HttpClient) {
    const storedUser = localStorage.getItem('currentUser');
    if (storedUser) {
      try {
        this.currentUserSubject.next(JSON.parse(storedUser));
      } catch (e) {
        localStorage.removeItem('currentUser');
      }
    }
  }

  login(credentials: any): Observable<any> {
    const body = new HttpParams()
      .set('username', credentials.username)
      .set('password', credentials.password);
    return this.http.post<any>(`${this.baseUrl}/login`, body, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    }).pipe(
      tap(response => {
        if (response && response.access_token) {
          localStorage.setItem('currentUser', JSON.stringify(response));
          this.currentUserSubject.next(response);
        }
      })
    );
  }

  logout(): void {
    localStorage.removeItem('currentUser');
    localStorage.removeItem('token');
    this.currentUserSubject.next(null);
  }

  getToken(): string | null {
    const user = this.currentUserSubject.value;
    return user ? user.access_token : null;
  }

  isAuthenticated(): boolean {
    return !!this.getToken();
  }
}
"""


def generate_auth_interceptor() -> str:
    """Generate HTTP interceptor for adding JWT token (`auth.interceptor.ts`)."""
    return """import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { AuthService } from '../services/auth.service';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const authService = inject(AuthService);
  const token = authService.getToken();

  if (token) {
    const clonedReq = req.clone({
      setHeaders: {
        Authorization: `Bearer ${token}`
      }
    });
    return next(clonedReq);
  }

  return next(req);
};
"""
