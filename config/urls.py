import traceback
from django.contrib import admin
from django.urls import include, path
class L(list):
    def append(self,*a,**k):
        print('APPEND',a); traceback.print_stack(limit=12); return super().append(*a,**k)
    def extend(self,*a,**k):
        print('EXTEND',a); traceback.print_stack(limit=12); return super().extend(*a,**k)
    def __iadd__(self,*a,**k):
        print('IADD',a); traceback.print_stack(limit=12); return super().__iadd__(*a,**k)
admin.site.site_header = "Личный кабинет ЕГЭ — администрирование"
admin.site.site_title = "ЛК ЕГЭ"
admin.site.index_title = "Управление данными"
urlpatterns = L([
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("cabinet.urls")),
])
print('INIT',id(urlpatterns),len(urlpatterns))
