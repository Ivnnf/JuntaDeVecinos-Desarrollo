from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
    BaseUserManager,
)
from django.db import models


class EstadoUsuario(models.TextChoices):
    VERIFICACION = "VERIFICACION", "Esperando verificación"
    ACTIVO = "ACTIVO", "Activo"
    SUSPENDIDO = "SUSPENDIDO", "Suspendido"
    BANEADO = "BANEADO", "Baneado"


class UsuarioManager(BaseUserManager):
    def create_user(self, username, email, password=None, **extra_fields):
        if not username:
            raise ValueError("El usuario debe tener username")

        if not email:
            raise ValueError("El usuario debe tener email")

        email = self.normalize_email(email)

        user = self.model(username=username, email=email, **extra_fields)

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, username, email, password, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        return self.create_user(username, email, password, **extra_fields)


class Usuario(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=150, unique=True)

    rut = models.CharField(
        max_length=12,
        unique=True,
        null=True,
        blank=True,
    )

    nombres = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )

    apellido_paterno = models.CharField(
        max_length=80,
        null=True,
        blank=True,
    )

    apellido_materno = models.CharField(
        max_length=80,
        null=True,
        blank=True,
    )

    fecha_nacimiento = models.DateField(
        null=True,
        blank=True,
    )

    sector = models.ForeignKey(
        "organizacion.Sector",
        on_delete=models.PROTECT,
        related_name="usuarios",
        null=True,
        blank=True,
    )

    estado_asociacion_sector = models.CharField(
        max_length=20,
        choices=[
            ("PENDIENTE", "Pendiente"),
            ("CONFIRMADA", "Confirmada"),
            ("RECHAZADA", "Rechazada"),
        ],
        null=True,
        blank=True,
        default=None,
    )
    
    motivo_rechazo_asociacion = models.TextField(
        null=True,
        blank=True,
    )

    confirmado_por_usuario = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="asociaciones_sector_confirmadas",
        null=True,
        blank=True,
    )

    fecha_confirmacion_sector = models.DateTimeField(
        null=True,
        blank=True,
    )

    email = models.EmailField(unique=True)

    totp_secret = models.TextField(
        null=True,
        blank=True,
    )

    totp_habilitado = models.BooleanField(
        default=False,
    )

    totp_requerido = models.BooleanField(
        default=True,
    )

    fecha_registro = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    is_staff = models.BooleanField(default=False)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    objects = UsuarioManager()

    def __str__(self):
        return self.username


class Rol(models.Model):
    nombre = models.CharField(
        max_length=50,
        unique=True,
    )

    def __str__(self):
        return self.nombre


class UsuarioRol(models.Model):
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name="roles_asignados",
    )

    rol = models.ForeignKey(
        Rol,
        on_delete=models.PROTECT,
        related_name="usuarios_asignados",
    )

    fecha_asignacion = models.DateTimeField(
        auto_now_add=True,
    )

    activo = models.BooleanField(
        default=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "rol"],
                name="uq_usuario_rol",
            ),
        ]

    def __str__(self):
        return f"{self.usuario.username} - {self.rol.nombre}"


class Perfil(models.Model):
    SEXO_MASCULINO = "M"
    SEXO_FEMENINO = "F"

    SEXO_CHOICES = [
        (SEXO_MASCULINO, "Masculino"),
        (SEXO_FEMENINO, "Femenino"),
    ]

    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name="perfil",
    )

    nombre_completo = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    rut = models.CharField(
        max_length=12,
        unique=True,
        null=True,
        blank=True,
    )

    fecha_nacimiento = models.DateField(
        null=True,
        blank=True,
    )

    sexo = models.CharField(
        max_length=1,
        choices=SEXO_CHOICES,
        null=True,
        blank=True,
    )

    region_id = models.IntegerField(
        null=True,
        blank=True,
    )

    comuna_id = models.IntegerField(
        null=True,
        blank=True,
    )

    direccion = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    jdv = models.IntegerField(
        null=True,
        blank=True,
    )

    imagen_1 = models.URLField(
        max_length=500,
        null=True,
        blank=True,
    )

    imagen_2 = models.URLField(
        max_length=500,
        null=True,
        blank=True,
    )

    imagen_o_doc = models.URLField(
        max_length=500,
        null=True,
        blank=True,
    )

    rol = models.ForeignKey(
        Rol,
        on_delete=models.PROTECT,
        default=3,
        related_name="perfiles",
    )

    estado = models.CharField(
        max_length=20,
        choices=EstadoUsuario.choices,
        default=EstadoUsuario.VERIFICACION,
    )

    cargo_id = models.IntegerField(
        default=6,
    )

    class Meta:
        verbose_name = "Perfil"
        verbose_name_plural = "Perfiles"
        ordering = ["nombre_completo"]

    def __str__(self):
        return f"{self.nombre_completo or 'Sin nombre'} " f"({self.rut or 'Sin RUT'})"


class HistorialGestionUsuario(models.Model):
    class TipoCambio(models.TextChoices):
        CARGO = "CARGO", "Cargo"
        ROL = "ROL", "Rol"
        ESTADO_CUENTA = "ESTADO_CUENTA", "Estado de cuenta"

        RESTABLECIMIENTO_2FA = (
            "RESTABLECIMIENTO_2FA",
            "Restablecimiento de 2FA",
        )

    usuario_objetivo = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name="historial_gestion_recibido",
    )

    realizado_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name="historial_gestion_realizado",
    )

    tipo_cambio = models.CharField(
        max_length=30,
        choices=TipoCambio.choices,
    )

    valor_anterior = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    valor_nuevo = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    detalle = models.CharField(
        max_length=500,
        null=True,
        blank=True,
    )

    fecha_cambio = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = [
            "-fecha_cambio",
            "-id",
        ]

    def __str__(self):
        return (
            f"{self.tipo_cambio} - "
            f"{self.usuario_objetivo.username} - "
            f"{self.realizado_por.username}"
        )


class CaracterizacionComunitaria(models.Model):
    class NivelEducacional(models.TextChoices):
        SIN_ESTUDIOS = "SIN_ESTUDIOS", "Sin estudios formales"
        BASICA = "BASICA", "Educación básica"
        MEDIA = "MEDIA", "Educación media"
        TECNICO = "TECNICO", "Técnico profesional"
        SUPERIOR = "SUPERIOR", "Educación superior"
        POSTGRADO = "POSTGRADO", "Postgrado"
        PREFIERE_NO_RESPONDER = (
            "PREFIERE_NO_RESPONDER",
            "Prefiero no responder",
        )

    class SituacionLaboral(models.TextChoices):
        TRABAJANDO = "TRABAJANDO", "Trabajando"
        ESTUDIANDO = "ESTUDIANDO", "Estudiando"
        DESEMPLEADO = "DESEMPLEADO", "Buscando empleo"
        JUBILADO = "JUBILADO", "Jubilado/a"
        LABORES_HOGAR = "LABORES_HOGAR", "Labores del hogar"
        OTRA = "OTRA", "Otra"
        PREFIERE_NO_RESPONDER = (
            "PREFIERE_NO_RESPONDER",
            "Prefiero no responder",
        )

    class TipoVivienda(models.TextChoices):
        CASA = "CASA", "Casa"
        DEPARTAMENTO = "DEPARTAMENTO", "Departamento"
        PIEZA = "PIEZA", "Pieza"
        OTRA = "OTRA", "Otra"
        PREFIERE_NO_RESPONDER = (
            "PREFIERE_NO_RESPONDER",
            "Prefiero no responder",
        )

    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name="caracterizacion_comunitaria",
    )

    cantidad_personas_hogar = models.PositiveSmallIntegerField()

    cantidad_menores_18 = models.PositiveSmallIntegerField(
        default=0,
    )
    cantidad_18_29 = models.PositiveSmallIntegerField(
        default=0,
    )

    cantidad_30_44 = models.PositiveSmallIntegerField(
        default=0,
    )

    cantidad_45_59 = models.PositiveSmallIntegerField(
        default=0,
    )
    cantidad_adultos_mayores = models.PositiveSmallIntegerField(
        default=0,
    )

    nivel_educacional = models.CharField(
        max_length=30,
        choices=NivelEducacional.choices,
    )

    situacion_laboral = models.CharField(
        max_length=30,
        choices=SituacionLaboral.choices,
    )

    tipo_vivienda = models.CharField(
        max_length=30,
        choices=TipoVivienda.choices,
    )

    acceso_internet = models.BooleanField(
        null=True,
        blank=True,
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
    )

    fecha_actualizacion = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Caracterización comunitaria"
        verbose_name_plural = "Caracterizaciones comunitarias"

    def __str__(self):
        return f"Caracterización - {self.usuario.username}"
