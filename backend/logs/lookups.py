"""PostgreSQL-only network lookup for CIDR searches (``source_ip`` within ``203.0.113.0/24``)."""

from django.db.models import GenericIPAddressField, Lookup


@GenericIPAddressField.register_lookup
class NetWithin(Lookup):
    lookup_name = "net_within"
    prepare_rhs = False  # the value is a validated network string, not a single address

    def as_postgresql(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        rhs, rhs_params = self.process_rhs(compiler, connection)
        return f"{lhs} <<= ({rhs})::inet", [*lhs_params, *rhs_params]
